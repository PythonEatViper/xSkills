# 1. 版本修订记录

| 版本号 | 日期 | 修订内容 |
|--------|------|---------|
| V1.0 | 2026-05-11 | 基于 planning_q/maneuver_planning 变道 decider 代码首版设计说明 |
| V1.1 | 2026-05-12 | 按模板重写，补充状态机、搜索、死区、回退完整设计 |

# 2. 概述

## 2.1 设计目的

- 本文档描述 planning_q/maneuver_planning 中变道决策模块的设计
- 说明其在自动驾驶系统中的职责边界、架构设计与核心逻辑
- 文档回答以下核心问题：
- 系统何时触发变道、何时不触发
- 系统何时取消变道、何时回退到原车道
- 变道执行过程中如何处理碰撞风险
- 搜索算法如何求解最优变道方案
- 死区（dead zone）如何影响变道决策

### 目标范围

- ManeuverPlanner 总入口
- DeciderFactory 编排工厂
- LaneChangeDecider 变道主编排器
- LaneChangeStateMachine 5 状态状态机
- FallbackDecider 回退决策
- ManeuverSearch A* 搜索求解器
- DeadZoneEstimator 死区估计器

### 非目标范围

- 轨迹优化器如何生成可跟踪曲线
- 感知预测内部建模细节
- 交叉口决策的完整算法细节

## 2.2 文档使用范围、关联文档

- 本文档面向 maneuver_planning 变道模块的维护者与使用方
- 用于快速理解模块入口与调用链、排查变道行为异常（触发/未触发/取消/回退）、调参时定位配置项与代码消费位置
- 核心关联代码：maneuver_planner/src/、maneuver_search/src/、fallback_decider/src/

## 2.3 缩写及专业术语解释

| 缩写 | 全称 | 说明 |
|------|------|------|
| LC | Lane Change | 变道 |
| LCP | Last Change Point | 任务允许的最后变道点 |
| RTGC | Rubber Tyred Gantry Crane | 场桥车道，跨此车道有特殊回退 |
| Fallback | Lane-change fallback | 变道中取消回原车道或缩安全距离 |
| Backup | Backup maneuver | 变道主方案外的保底跟车方案 |
| Dead zone | Dead zone | 超过后不应再触发新变道的区域 |
| Preferred | Preferred maneuver | 最优 maneuver 方案 |

# 3. 运行环境

## 3.1 仿真环境

- 本模块依赖以下有效输入：
- NavigationModule 与 QMap（route graph、lanelet 投影）
- 有效的 RouteGraph
- 车辆当前 VehicleState
- 动态障碍物与特殊障碍物
- 静态稀疏点云或栅格地图
- 上一周期 ManeuverExecutionStatus
- 若 QMap 为空、RouteGraph 无效、ego 无法投影 → 退化为 fail-safe hard stop

## 3.2 实车环境

| 模块 | 说明 |
|------|------|
| NavigationModule | 需稳定提供 route graph、lanelet 投影、lane extend |
| ManeuverExecutionStatus | 需回传 executing_maneuver_id、collision_info |
| TaskInfo.interrupt_list | 承载 kCancelLaneChange 等信号 |
| 车辆状态 | 底盘模式、车速、挂车状态 |
| 感知输入 | 动态障碍物、特殊障碍物、点云/栅格地图 |

# 4. 系统总体结构

## 4.1 产品间逻辑架构

- 变道决策位于 maneuver planning 内部，处于规划链路中游
- 上游：任务系统下发 route graph → 地图导航提供 lanelet 拓扑 → 感知预测提供障碍物 → 轨迹执行反馈
- 下游：输出 ManeuverOptions 给轨迹规划与控制

## 4.2 产品内部逻辑架构

- 第一层（ManeuverPlanner::Solve）：校验 task/scene，运行 ObjectLevelDecision
- 第二层（DeciderFactory::RunFactory）：急刹检测 → RouteGraph 检查 → Costmap 构建 → Occupancy 构建 → LaneChangeDecider + IntersectionDecider + OvertakeRequester 并行 → MergeDeciderResults
- 第三层（LaneChangeDecider）：状态机推进 → 搜索/沿用 → 死区估计 → 回退决策 → 后处理

# 5. 系统接口设计

- 主入口：LaneChangeDecider::OfferManeuvers()

### 核心输入

- current_time、cost_map、occupancies、tf_map_to_odom
- vehicle_state（位姿、速度、底盘、挂车）
- tracked_ego_pose（node_index、s、lanelet_id）
- maneuver_execution_status（executing_maneuver_id）
- route_graph、backward_motion
- host_cancel_lane_change、task_cancelling

### 输出

- ManeuverOptions（preferred + backup 优先级列表）
- ManeuverState（kLaneChanging / kCancelling / kStuck）
- Debug：lane_change_debug、lane_occupancies、all_maneuver_segments

# 6. 场景拆解

### 典型场景

1. 纯跟车无需变道 — 搜索得 lane follow 方案
2. 路由要求前方变道 — 搜索得 lane change maneuver
3. 临近 LCP — 启用 aggressive lane change
4. 变道中目标车道冲突 — 停车等待 → fallback / shrink
5. 已过最后 fallback 点 — 缩 safety margin 硬完成
6. 任务取消 — preferred 退化为 lane follow

### 失效和降级场景

- 地图为空 / 投影失败 → fail-safe hard stop
- RouteGraph 无效 → 回退上帧 graph
- 搜索结果为空 → 保留 fail-safe pair
- Fallback 不可算 → shrink margin 继续（非 silent fail）

### 关键 Corner Case

- 半变道静止（stuck > 90s）：清 stop info 继续推进
- Fallback ↔ LC 振荡：minimum duration 3s + 横向/角度阈值
- Backup 不被错误固化：FixLaneChangeState 排除 backup_selected
- Short path goal 限制：默认禁止越过 short path goal 后变道
- RTGC 场景：跨 RTGC 车道时启用特殊回退

# 7. 详细设计

## 7.1 ManeuverSearch（A* 搜索）

- 搜索空间：lane grid 离散化网格，每个节点包含 lane_id、s、速度
- Action 空间：FollowLane、LaneChangeLeft、LaneChangeRight
- 约束：max_iteration=800、max_distance_m=90.0、max_deduction_time_s=45.0
- 每个 action 必须通过 ActionValidation（碰撞 + 拓扑合法性）
- PostCompleteSolution：障碍物前 stop 时补全方案
- LaneFollowBeforeDeadZone：dead zone 前生成保守 backup
- 若 preferred 不含 lane change → 自动清除 backup

## 7.2 DeadZoneEstimator（死区估计）

- 在任务存在合法 LCP 时启用
- 三区域划分：
  - Passable：距离 LCP 足够远，正常搜索
  - PreDeadZone：过渡区，搜索收紧后续状态
  - DeadZone：超过后不再触发新变道
- 计算依据：LCP 位置 + 车速 + 挂车长度 + lanelet 拓扑
- 影响搜索 depth、state retention、backup 生成（fallback 不受影响）

## 7.3 LaneChangeStateMachine（5 状态状态机）

### 状态转换

- LaneFollowing → LaneChanging：FixLaneChangeState 通过
- LaneChanging → LaneFollowing：变道完成
- LaneChanging → Cancelling：fallback_executed && !backup_selected
- LaneChanging → LaneChangeStuck：静止 > 90s
- Cancelling → LaneFollowing：回退完成
- Cancelling → FallbackStuck：静止 > 90s

### 固化进入 LaneChanging 条件

- lc.source_s_constraint.upper + 1.5m > ego_s（未过终点）
- ego_s - lc.source_s_constraint.lower <= 6.0m（接近起点）
- !running_state.backup_selected（排除 backup）

### 变道完成条件

- |target_projection.y()| <= 0.8m（横向偏差）
- target_id == completion_point.id
- completion_point.s_m - target_projection.x() < 1.0m（纵向剩余）

### 回退完成条件

- duration >= 3.0s（避免振荡）
- |target_projection.y()| <= 0.5m（横向偏差）
- |target_heading_error| <= 角度阈值

## 7.4 FallbackDecider（回退决策）

- 仅在 kLaneChanging 且跨 RTGC 车道时启用

### 三层决策链

1. 碰撞检测 + 停车等待：静态 5.0s / 动态 3.5s 确认
2. 缩 safety margin：碰撞距离 > 8.0m 且环境已确认 → 缩 margin 继续完成
3. 生成 FallbackManeuver：碰撞距离 < 8.0m + 速度 < 0.5m/s + 未过最后 fallback 点

### 关键行为

- 主机取消变道（Hard Fallback）：kCancelLaneChange 信号触发，timer 保持 10s
- Horn 逻辑：重启鸣笛提醒，上限 2 次/每次变道
- 已过最后 fallback 点：不再回退，缩 margin 硬完成
- FallbackManeuver 标记为 is_uninterruptible

## 7.5 默认关键参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| enable_fallback | false | 默认关闭（源码完备但配置不启用） |
| enable_backup_maneuver | true | 默认开启 backup |
| enable_aggressive_lane_change | true | 默认开启激进变道 |
| fix_state_s_threshold | 6.0m | 固化进入 LaneChanging |
| approach_target_lateral_threshold | 0.8m | 变道完成横向阈值 |
| min_safety_margin | 8.0m | fallback shrink 后最小安全裕度 |
| fallback_speed_threshold | 0.5 m/s | 触发真实 fallback |
| environment_stationary_time_s | [5.0, 3.5] | 静/动态停车确认 |
| fallback_stuck_time_threshold | 90.0s | stuck 判定 |
| backup_maneuver_speed_limit_mps | 2.0 m/s | backup 速度上限 |
| lane_change_speed_limit_mps | 6.0 m/s | LC 速度上限 |
| search.max_iteration | 800 | A* 搜索最大迭代 |
| search.max_distance_m | 90.0m | 搜索前向距离 |

# 8. 异常处理设计

- 地图缺失 / 投影失败 → fail-safe hard stop
- RouteGraph 无效 → 回退上帧 graph
- 搜索失败 → 保留 fail-safe pair
- Fallback 不可算 → shrink margin 继续（非 silent fail）
- 变道 stuck > 90s → 清 stop info 继续推进
- 回退 stuck > 90s → 清 stop info 继续推进
- 主机取消变道 → hard fallback 保持 10s
- 交叉口与变道同时存在 → 变道优先，填入交叉口 stop info
- 任务取消 → preferred 退化为 lane follow

- 系统优先选择"可解释且可继续推进"的降级方式
- 实车和仿真应覆盖：半变道停车、动态风险长期存在、主机取消变道

# 9. 前置依赖

### 核心外部依赖

- NavigationModule：lanelet 投影、route graph
- Scene costmap / 点云 / 动态障碍物 / 特殊障碍物
- TrajectoryExecutionStatus：executing_maneuver_id
- TaskInfo.interrupt_list：kCancelLaneChange
- ChassisMode：stuck 检测在 auto 模式下生效

### 功能影响范围

- 直接影响 lane change / lane follow 行为切换
- 影响 intersection 与 lane change 的行为仲裁
- 影响 route graph 任务能否按时完成变道
- 影响 backup 的存在与执行器选择

# 10. 性能及安全要求

## 10.1 性能要求规划

- 搜索复杂度：max_iteration=800、max_distance_m=90.0、max_deduction_time_s=45.0
- Occupancy 构建是性能瓶颈，需对 scope 内所有 lanelet 组合 grid map 与 obstacle occupancy

## 10.2 安全指标

1. 新发起变道必须通过 occupancy + route graph 搜索
2. 变道执行期引入动/静态风险二次确认
3. 优先停车观察，再 fallback 或 shrink 完成
4. FallbackManeuver 标记为 is_uninterruptible
5. Stuck > 90s 清 stop，避免长期停在车道中间
6. FixLaneChangeState 排除 backup_selected
7. LF before dead zone 作为默认 backup 方案

# 11. 风险与措施

| 序号 | 风险点 | 概率 | 影响 | 风险描述 | 应对措施 |
|------|--------|------|------|---------|---------|
| 1 | fallback 配置与代码理解不一致 | 中 | 中 | 代码有 fallback 逻辑但默认关闭 | 排查时确认 enable_fallback |
| 2 | backup / preferred 识别错误 | 低 | 高 | 执行器回传异常时状态机误判 | 保证 executing_maneuver_id 稳定 |
| 3 | dead zone / short path goal 被忽略 | 中 | 高 | 误以为搜索不到是 occupancy 问题 | 同步检查 LCP、short path goal |
| 4 | stuck 策略过于激进 | 低 | 高 | 清 stop 继续挤出，极端窄路需验证 | 覆盖半变道静止场景测试 |
| 5 | merge 仲裁掩盖交叉口策略 | 低 | 中 | LaneChanging 时变道优先 | 确认 stop info 填入准确性 |
| 6 | prepare 限速消失过快 | 低 | 中 | timer fade 后限速瞬间解除 | 建议增加渐变恢复 |
