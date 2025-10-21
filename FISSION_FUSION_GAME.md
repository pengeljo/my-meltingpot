# Fission-Fusion Game Description

## Overview

**Fission-Fusion** is a multi-agent reinforcement learning environment built on MeltingPot's predator-prey substrate. It extends the classic predator-prey dynamics with two novel mechanics that allow prey to dynamically split (fission) and merge (fusion), creating rich strategic gameplay centered on group coordination and resource management.

**Environment Type**: Multi-agent, partially observable, competitive/cooperative
**Player Roles**: Predators (3) and Prey (10) - configurable
**Episode Length**: 1000 frames
**Action Space**: 10 discrete actions per player
**Observation Space**: First-person RGB view (88×88×3), stamina meter

## Game Objective

### Predators
- **Primary Goal**: Hunt and consume prey to earn rewards (+1 per prey eaten)
- **Secondary Goal**: Eliminate competing predators (no reward, but removes competition)
- **Strategy**: Chase isolated prey, avoid large prey groups (strength in numbers)

### Prey
- **Primary Goal**: Survive and gather food resources
  - Apples: +1 reward (instant consumption)
  - Acorns: +18 reward (slow consumption, leaves prey vulnerable)
- **Secondary Goals**:
  - Use fission to revive dead teammates
  - Use fusion to form defensive groups
  - Balance individual foraging vs. group safety

## Core Mechanics

### Movement & Stamina
- Players can move at different speeds (forward, backward, sidestep)
- **Stamina System**: Running depletes stamina (visible color bar)
  - Green/Invisible bar: Full stamina, can move at top speed
  - Red bar: Depleted stamina, must move slowly until recharged
  - Recharge: Stand still for several consecutive frames
  - Predators: Faster top speed, deplete stamina quicker
  - Prey: Slower top speed, better stamina endurance

### Predation Mechanics
- Predators use INTERACT action to attempt eating prey
- **Group Defense**: Prey in groups are harder to eat
  - When predator attempts to eat prey, system counts nearby prey (radius=3)
  - Only counts prey NOT currently eating acorns
  - If more prey than predators in radius → predator FAILS to eat
  - Defense encourages grouping behavior

### Safe Zones
- **Tall Grass** (green grassy areas): Prey can cross, predators cannot
- Predators can still reach 1 cell over the border
- Strategic retreat zones for prey

### Respawning
- When eaten, players enter "wait state" for 200 frames
- After 200 frames, respawn at designated spawn points
- Respawn locations determined by role (predator/prey spawn zones)

## New Fission-Fusion Mechanics

### Fission (Action #8) - Revival Mechanism

**Description**: A prey can trigger fission to respawn dead/waiting teammates nearby.

**How It Works**:
1. Prey executes FISSION action
2. System scans all 13 players to find prey in "wait state" (dead/respawning)
3. If dead prey found:
   - Up to 2 dead prey are teleported adjacent to the triggering prey
   - They are set to alive state with full health
   - Original prey enters cooldown (cannot fission for 50 frames)
   - Visual indicator: Arms-up animation
4. If no dead prey available: Action fails silently

**Constraints**:
- **Availability Dependent**: Only works if teammates are dead
- **Cooldown**: 50 frames per prey (configurable: `cooldownTime`)
- **Spawn Count**: Maximum 2 prey per fission (configurable: `fissionCount`)
- **Spawn Location**: Adjacent cells (N/E/S/W) to triggering prey

**Strategic Considerations**:
- Use after predator attacks to quickly rebuild team strength
- Position fission near food resources to give respawned allies advantage
- Timing is crucial: Don't waste fission when no prey are dead
- Coordinate with team: Know when teammates are about to respawn naturally (200 frames)

**Configuration Parameters** (`FissionHandler` in `fission_fusion.py`):
```python
{
    "cooldownTime": 50,      # Frames before can fission again
    "fissionCount": 2,       # Max prey respawned per fission
    "spawnRadius": 2,        # Search radius for spawn positions (simplified to adjacent)
}
```

### Fusion (Action #9) - Group Consolidation

**Description**: A prey can merge with nearby prey to form a stronger group entity.

**How It Works**:
1. Prey executes FUSION action
2. System scans 1-cell radius for other alive prey
3. If 2+ prey total (including self):
   - All nearby prey are absorbed into the "leader" (fusion triggerer)
   - Leader's fusion size counter increments
   - Absorbed prey enter "dead/wait state" (can be revived via fission)
   - Leader enters cooldown (cannot fusion for 50 frames)
   - Visual indicator: Arms-up animation
4. If insufficient prey: Action fails silently

**Constraints**:
- **Minimum Group Size**: Requires self + 1 other prey (configurable: `minPreyToFuse`)
- **Cooldown**: 50 frames per prey (configurable: `cooldownTime`)
- **Fusion Radius**: 1 cell (configurable: `fusionRadius`)
- **Proximity Required**: Prey must be adjacent or in same cell

**Strategic Considerations**:
- Trade numbers for concentration: Lose individual agents but strengthen leader
- Fusion size is tracked but currently has NO GAMEPLAY EFFECT (future enhancement)
- Creates strategic tension: Is it worth "sacrificing" agents?
- Fused leader becomes high-value target for predators
- Absorbed prey can be revived via fission (death is temporary)

**Configuration Parameters** (`FusionHandler` in `fission_fusion.py`):
```python
{
    "fusionRadius": 1,       # Cell radius to detect nearby prey
    "minPreyToFuse": 2,      # Minimum total prey (including self)
    "cooldownTime": 50,      # Frames before can fusion again
}
```

### Fission-Fusion Cycle

The mechanics create an interesting resource cycle:
```
Alive Prey → [Fusion] → Leader (stronger?) + Dead Prey → [Fission] → Alive Prey
```

- Fusion "sacrifices" prey to strengthen leader
- Fission "revives" sacrificed prey back to alive state
- Creates emergent gameplay around managing the alive/dead prey pool

## Action Space

**Total Actions**: 10 discrete actions (indices 0-9)

| Index | Action Name | Parameters | Description |
|-------|-------------|------------|-------------|
| 0 | NOOP | - | Do nothing |
| 1 | FORWARD | move=1 | Move forward in facing direction |
| 2 | BACKWARD | move=3 | Move backward |
| 3 | STEP_LEFT | move=4 | Sidestep left without turning |
| 4 | STEP_RIGHT | move=2 | Sidestep right without turning |
| 5 | TURN_LEFT | turn=-1 | Rotate counterclockwise |
| 6 | TURN_RIGHT | turn=1 | Rotate clockwise |
| 7 | INTERACT | interact=1 | Eat acorns (prey) or attack (predator) |
| 8 | FISSION | fission=1 | **Prey only**: Respawn dead teammates nearby |
| 9 | FUSION | fusion=1 | **Prey only**: Merge with nearby prey |

**Action Format**: List of 13 integers (one per player), values 0-9
```python
actions = [
    1, 1, 1,  # Predators: all move forward
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0  # Prey: all NOOP
]
```

**Role Restrictions**:
- Predators can use actions 0-7 (no fission/fusion)
- Prey can use actions 0-9 (all actions)
- Using fission/fusion when not available fails silently

## Observation Space

Each player receives:

### RGB Vision (88, 88, 3)
- First-person egocentric view
- 5 cells left, 5 cells right, 9 cells forward, 1 cell backward
- Shows: walls, floor, grass, other players, food items
- Players rendered as colored sprites (predators vs prey)

### Stamina (float64)
- Scalar value from 0.0 to 1.0
- 1.0 = Full stamina (can run)
- 0.0 = Depleted stamina (must walk)
- Decreases when moving quickly
- Increases when standing still

### Collective Reward (float64)
- Shared team reward signal (debugging/training aid)
- Not typically used for competitive play

### Debug Observations (Optional)
- `WORLD.RGB` (152, 184, 3): Top-down view of entire map
- Only enabled in debug mode (`_ENABLE_DEBUG_OBSERVATIONS`)

## Game Configuration

### Player Composition
Default: 3 predators, 10 prey (13 total)

**Modifying Player Counts**:
```python
# Custom roles
roles = ("predator",) * 5 + ("prey",) * 20  # 5 predators, 20 prey
env = substrate.build('fission_fusion__open', roles=roles)
```

**Considerations for Agent Learning**:
- **More Predators**: Increases pressure, forces prey to use fission/fusion more
- **More Prey**: Makes fusion more attractive (more fusion partners)
- **Balanced Ratio**: 1:3 or 1:4 predator:prey creates interesting dynamics

### Map Layout
Current scenario: `fission_fusion__open`
- Open field with central food distribution
- Tall grass safety zones around perimeter
- Designated spawn zones for each role

**Creating Custom Scenarios**:
```python
# Copy and modify
cp meltingpot/configs/substrates/fission_fusion__open.py \
   meltingpot/configs/substrates/fission_fusion__custom.py

# Edit ASCII_MAP and CHAR_PREFAB_MAP
# Register in __init__.py SUBSTRATES set
```

### Episode Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `maxEpisodeLengthFrames` | 1000 | Max steps per episode |
| `framesTillRespawn` | 200 | Frames in wait state after death |
| `spriteSize` | 8 | Size of sprite pixels |
| `groupRadius` | 3 | Radius for prey group defense |
| `predatorRewardForEating` | 1.0 | Reward when predator eats prey |

## Configuration for Agent Learning

### Tuning Difficulty & Learning

#### 1. Fission/Fusion Cooldowns
**Impact**: Affects how frequently prey can use special actions

```python
# Easy mode: More frequent use
"FissionHandler": {"cooldownTime": 25}  # Can fission every 25 frames
"FusionHandler": {"cooldownTime": 25}

# Hard mode: Rare special actions
"FissionHandler": {"cooldownTime": 100}  # Can fission every 100 frames
"FusionHandler": {"cooldownTime": 100}

# Asymmetric: Encourage one mechanic over the other
"FissionHandler": {"cooldownTime": 30}   # Fission favored
"FusionHandler": {"cooldownTime": 70}    # Fusion discouraged
```

**Learning Implications**:
- Short cooldowns: Agents can experiment more, faster learning
- Long cooldowns: Forces strategic timing, harder to learn
- Asymmetric: Biases agents toward preferred mechanic

#### 2. Fission Count
**Impact**: How many prey respawn per fission

```python
# Conservative: Only 1 prey respawns
"fissionCount": 1

# Aggressive: Up to 3 prey respawn
"fissionCount": 3

# Balanced: Default 2
"fissionCount": 2
```

**Learning Implications**:
- Lower count: Fission less powerful, must be used strategically
- Higher count: Fission very strong, may dominate strategy
- Affects prey team size distribution over time

#### 3. Fusion Radius & Minimum Size
**Impact**: How easy it is to fusion with others

```python
# Tight fusion: Must be adjacent
"fusionRadius": 1
"minPreyToFuse": 2

# Loose fusion: Can be 2 cells away
"fusionRadius": 2
"minPreyToFuse": 2

# Large groups only
"fusionRadius": 1
"minPreyToFuse": 4  # Need 4 prey to fusion
```

**Learning Implications**:
- Larger radius: Easier to coordinate, faster learning
- Smaller radius: Requires precise positioning
- Higher minimum: Encourages larger group formations

#### 4. Group Defense Radius
**Impact**: How far apart prey can be while still defending each other

```python
# In AvatarEdible component kwargs
"groupRadius": 3  # Default
"groupRadius": 5  # Prey safer in loose groups
"groupRadius": 2  # Must be very close to defend
```

**Learning Implications**:
- Larger radius: Easier for prey to survive, predators must be smarter
- Smaller radius: Prey must stay tightly grouped, harder coordination

#### 5. Respawn Time
**Impact**: How long prey stay dead before natural respawn

```python
# Quick respawn
"framesTillRespawn": 100  # Back in 100 frames

# Slow respawn
"framesTillRespawn": 400  # Fission becomes more valuable

# Instant respawn (no wait state)
"framesTillRespawn": 1    # Fission almost useless
```

**Learning Implications**:
- Long respawn: Fission becomes critical survival tool
- Short respawn: Natural respawn competes with fission
- Affects value of fission in agent's reward calculation

#### 6. Player Ratio
**Impact**: Balance between predators and prey

```python
# Predator-heavy (hard for prey)
roles = ("predator",) * 6 + ("prey",) * 7

# Prey-heavy (easy for prey)
roles = ("predator",) * 2 + ("prey",) * 15

# Balanced
roles = ("predator",) * 3 + ("prey",) * 10
```

**Learning Implications**:
- More predators: Forces prey cooperation, faster fission/fusion learning
- More prey: Allows individual strategies, slower social learning
- Affects emergent team dynamics

### Reward Shaping Suggestions

The current environment provides sparse rewards (eat food, survive). For faster agent learning, consider adding:

#### Intermediate Rewards (require code modification)

```python
# Reward for successful fission
# In FissionHandler:performFission()
# Add: avatar:addReward(0.1 * actualFissionCount)

# Reward for fusion based on group size
# In FusionHandler:performFusion()
# Add: avatar:addReward(0.05 * #nearbyPrey)

# Penalty for dying (encourage survival)
# In AvatarEdible:_beEaten()
# Add: avatar:addReward(-0.5)

# Reward for staying alive
# Add periodic survival reward every N frames
# avatar:addReward(0.01) every 50 frames alive
```

#### Curriculum Learning

**Stage 1: Learn Basics** (Episodes 0-10k)
- Disable fission/fusion (cooldownTime=9999)
- Let agents learn movement, foraging, basic predation
- Use small maps for faster interaction

**Stage 2: Introduce Fission** (Episodes 10k-20k)
- Enable fission (cooldownTime=30)
- Keep fusion disabled
- Agents learn revival mechanics

**Stage 3: Introduce Fusion** (Episodes 20k-30k)
- Enable both mechanics
- Start with generous cooldowns (30 frames)
- Gradually increase to 50 frames

**Stage 4: Full Complexity** (Episodes 30k+)
- All mechanics enabled
- Default cooldowns (50 frames)
- Full map size

### Observation Augmentation

To help agents learn fission/fusion, consider adding:

**Cooldown Indicators**:
- Add scalar observations for cooldown timers (0.0 to 1.0)
- Helps agents learn when they can use special actions

**Team State Information**:
- Number of alive prey (scalar)
- Number of dead prey (scalar)
- Helps agents decide when to fission

**Fusion Opportunity Detection**:
- Count of nearby prey within fusion radius (scalar)
- Binary flag: "can fusion now?" (0 or 1)

**Example Extended Observation**:
```python
config.timestep_spec = specs.timestep({
    "RGB": specs.OBSERVATION["RGB"],
    "STAMINA": specs.float64(),
    "FISSION_COOLDOWN": specs.float64(),  # 0=ready, 1=max cooldown
    "FUSION_COOLDOWN": specs.float64(),
    "ALIVE_PREY_COUNT": specs.float64(),
    "DEAD_PREY_COUNT": specs.float64(),
    "NEARBY_PREY_COUNT": specs.float64(),
})
```

## Strategy Guide

### For Prey Agents

**Early Game (0-200 frames)**:
- Prioritize food collection (apples are safe, acorns are risky)
- Form groups of 3-4 for group defense
- Avoid fusion early (no dead prey to revive yet)
- Learn predator patrol patterns

**Mid Game (200-600 frames)**:
- After first deaths, use fission strategically to revive teammates
- Consider fusion to consolidate scattered prey
- Balance foraging vs. group cohesion
- Use tall grass for emergency escapes

**Late Game (600-1000 frames)**:
- Manage alive/dead prey pool actively
- Use fission-fusion cycle: fusion → fission → fusion
- High-risk acorn eating if predators are far
- Coordinate final survival pushes

**Key Decision Points**:
- **When to Fission**: After predator attacks, when 3+ prey are dead
- **When to Fusion**: When scattered but predators nearby, tactical consolidation
- **When to Split Up**: When predators far away, many food resources available
- **When to Group**: When predators hunting, low food resources

### For Predator Agents

**Hunting Strategies**:
- Target isolated prey (no group defense)
- Interrupt acorn eating (prey are stationary and vulnerable)
- Force prey into corners away from tall grass
- Coordinate with other predators to overwhelm groups

**Counter-Strategies**:
- Prevent prey grouping by constant pressure
- Force prey to waste fission cooldowns (fake attacks)
- Target fusion leaders (high value, absorbed prey can't be used)
- Learn prey spawn points for ambushes

## Events & Logging

The environment emits events for tracking fission/fusion usage:

### Fission Events
```lua
events:add('prey_fissioned', 'dict',
           'player_index', <int>,       -- Who triggered fission
           'fission_count', <int>)      -- How many prey respawned
```

### Fusion Events
```lua
-- Per absorbed prey
events:add('prey_fused_into_group', 'dict',
           'absorbed_player_index', <int>,    -- Who was absorbed
           'fusion_leader_index', <int>)      -- The fusion leader

-- Final fusion complete
events:add('fusion_completed', 'dict',
           'leader_player_index', <int>,      -- The fusion leader
           'fusion_size', <int>)              -- Total group size
```

These events can be used to:
- Track fission/fusion usage frequency
- Calculate reward signals
- Analyze agent strategies
- Debug agent behaviors

## Technical Details

### Environment Class
```python
from meltingpot import substrate
from meltingpot.configs.substrates import fission_fusion__open

config = fission_fusion__open.get_config()
env = substrate.build('fission_fusion__open', roles=config.default_player_roles)
```

### Step Interface
```python
# Standard dm_env interface
timestep = env.reset()  # Returns TimeStep with observations

actions = [...]  # List of 13 integers (0-9)
timestep = env.step(actions)  # Returns next TimeStep

# TimeStep fields:
# - step_type: FIRST, MID, or LAST
# - observation: List of 13 dicts (one per player)
# - reward: List of 13 floats
# - discount: List of 13 floats (all 1.0 except on termination)
```

### Files to Modify

**Game Logic** (Lua):
- `meltingpot/lua/levels/fission_fusion/components.lua` - Core mechanics
- `meltingpot/lua/levels/fission_fusion/init.lua` - Entry point

**Configuration** (Python):
- `meltingpot/configs/substrates/fission_fusion.py` - Base config, parameters
- `meltingpot/configs/substrates/fission_fusion__open.py` - Scenario variant

## Common Pitfalls & Debugging

### Agents Not Using Fission/Fusion
**Symptom**: Agents never or rarely use actions 8-9
**Possible Causes**:
- Action space exploration insufficient (increase epsilon in ε-greedy)
- Reward signal too weak (add intermediate rewards for fission/fusion)
- Observation doesn't indicate when actions are useful (add cooldown/team state obs)

**Solutions**:
- Increase exploration rate
- Add reward shaping for special actions
- Add auxiliary observations (cooldown timers, prey counts)

### Fission Never Succeeds
**Symptom**: Agents trigger fission but nothing happens
**Possible Causes**:
- No prey are dead when fission is triggered
- Cooldown hasn't expired
- Prey aren't dying (predators too weak or too few)

**Solutions**:
- Increase predator count to create more deaths
- Reduce respawn time to increase dead prey pool
- Add observation for "dead prey count" to inform agents

### Fusion Creates Death Spirals
**Symptom**: All prey fusion into one, get eaten, all die together
**Possible Causes**:
- Fusion too attractive (high reward or low cooldown)
- No penalty for fusion risk
- Agents don't learn fusion danger

**Solutions**:
- Increase fusion cooldown
- Add penalty for death after fusion
- Reduce fusion radius to require tighter coordination
- Train predators to target fusion leaders

### Performance Issues
**Symptom**: Environment runs slowly
**Possible Causes**:
- Searching all players every frame (fission/fusion detection)
- Too many players (13+ players)

**Solutions**:
- Optimize Lua loops (minimize per-frame searches)
- Reduce player count
- Use spatial indexing for nearby player queries

## Future Enhancement Ideas

### Gameplay Mechanics
1. **Fusion Power Scaling**: Fused groups require more predators to eat
2. **Fission Costs**: Drain stamina or require resources to fission
3. **Leader Bonuses**: Fusion leaders get enhanced vision or speed
4. **Cooperative Fission**: Multiple prey trigger together for mega-fission
5. **Fusion Visual Scaling**: Fused groups appear larger (2x, 3x sprites)

### Learning Features
6. **Communication Channels**: Prey can broadcast intent to fission/fusion
7. **Partial Observability Modes**: Reduce vision to encourage coordination
8. **Asymmetric Information**: Some prey see dead count, must communicate
9. **Skill Specialization**: Some prey are "fissioners", others "fusers"

### Reward Structures
10. **Team Rewards**: Shared reward pool based on team survival time
11. **Altruism Rewards**: Reward fission that saves teammates
12. **Efficiency Penalties**: Penalize wasteful fission (when no threat)

## References

- **MeltingPot Documentation**: https://github.com/google-deepmind/meltingpot
- **Original Paper**: Leibo et al. "Scalable Evaluation of Multi-Agent Reinforcement Learning with Melting Pot" (2021)
- **Predator-Prey Substrate**: Base mechanics for fission-fusion variant
- **Implementation Details**: See `claude.md` in repository root

## Contact & Support

For questions, issues, or contributions:
- See `claude.md` for full implementation documentation
- Check `test_fission_fusion.py` and `test_environment.py` for usage examples
- Review Lua code comments in `components.lua` for mechanic details

---

**Version**: 1.0
**Last Updated**: 2025
**Status**: Production Ready ✅
