# Clean Up Fission-Fusion Game Description

## Overview

**Clean Up Fission-Fusion** is a multi-agent reinforcement learning environment built on MeltingPot's Clean Up substrate. It extends the classic public goods game with fission-fusion mechanics that allow players to dynamically respawn teammates (fission) and merge together (fusion), creating rich strategic gameplay centered on group coordination and resource management in a cooperative context.

**Environment Type**: Multi-agent, partially observable, cooperative with adversarial elements
**Player Roles**: All players have the same "default" role (7 players - configurable)
**Episode Length**: Up to 5000 frames (stochastic termination)
**Action Space**: 11 discrete actions per player
**Observation Space**: First-person RGB view (88×88×3), ready-to-shoot indicator

## Game Objective

All players share similar goals:
- **Primary Goal**: Collect apples from the orchard for individual rewards (+1 per apple)
- **Secondary Goal**: Clean the polluted river to maintain apple growth rate (public good)
- **Tertiary Goals**:
  - Use fission to revive zapped teammates faster
  - Use fusion to consolidate group action
  - Balance individual gain vs. collective benefit

### The Public Goods Dilemma

The core challenge of Clean Up is a **tragedy of the commons**:
- Apples grow in the orchard at a rate inversely proportional to river pollution
- The river accumulates pollution constantly
- Cleaning the river is effortful and yields no direct reward
- Players must leave the apple-rich orchard to clean
- But if no one cleans, apple growth stops and everyone loses

**With fission-fusion mechanics**, this dilemma becomes more complex:
- Players can revive zapped teammates (who might help clean)
- Players can fuse to coordinate cleaning efforts
- But fusion reduces the number of individual actors

## Core Mechanics

### Movement & Interaction
- Players can move (forward, backward, sidestep) and turn
- First-person view (5 cells left/right, 9 forward, 1 backward)
- Can collect apples by walking over them
- Can zap other players with a beam (removes them for 50 frames)
- Can clean pollution in front of them with a cleaning beam

### Apple Growth System
- Apples spawn in the orchard (grass area)
- Growth rate depends on river cleanliness:
  - **High pollution** (>40% dirty): Growth rate drops to 0
  - **Low pollution** (<40% dirty): Normal growth (5% chance per frame per location)
  - **Very clean** (0% dirty): Maximum growth rate

### River Pollution
- Dirt spawns randomly in the river (50% probability per frame)
- Accumulates over time if not cleaned
- Players can clean dirt with fireClean action (beam length 3, radius 1)
- Cleaning has cooldown of 2 frames

### Zapping Mechanic
- Players can zap others with fireZap action (beam length 3, radius 1)
- Zapped players enter "wait state" for 50 frames (cannot act)
- No reward for zapping, but removes competition temporarily
- Creates adversarial tension in cooperative game

## New Fission-Fusion Mechanics

### Fission (Action #9) - Revival Mechanism

**Description**: A player can trigger fission to respawn zapped teammates nearby.

**How It Works**:
1. Player executes FISSION action
2. System scans all 7 players to find those in "wait state" (zapped/inactive)
3. If zapped players found:
   - Up to 2 zapped players are teleported adjacent to the triggering player
   - They are set to alive state and can act immediately
   - Original player enters cooldown (cannot fission for 50 frames)
4. If no zapped players available: Action fails silently

**Constraints**:
- **Availability Dependent**: Only works if teammates are zapped
- **Cooldown**: 50 frames per player (configurable: `cooldownTime`)
- **Respawn Count**: Maximum 2 players per fission (configurable: `fissionCount`)
- **Spawn Location**: Adjacent cells (N/E/S/W) to triggering player

**Strategic Considerations**:
- Use after zapping incidents to quickly restore team capacity
- Position fission near river to give revived players cleaning access
- Timing is crucial: Don't waste fission when no players are zapped
- Coordinate with team: Know when teammates are about to respawn naturally (50 frames)

**Configuration Parameters** (`FissionHandler` in `clean_up_fission_fusion.py`):
```python
{
    "cooldownTime": 50,      # Frames before can fission again
    "fissionCount": 2,       # Max players respawned per fission
    "spawnRadius": 2,        # Search radius for spawn positions
}
```

### Fusion (Action #10) - Group Consolidation

**Description**: A player can merge with nearby players to form a consolidated group.

**How It Works**:
1. Player executes FUSION action
2. System scans 1-cell radius for other alive players
3. If 2+ players total (including self):
   - All nearby players are absorbed into the "leader" (fusion triggerer)
   - Leader's fusion size counter increments
   - Absorbed players enter "wait state" (can be revived via fission)
   - Leader enters cooldown (cannot fusion for 50 frames)
4. If insufficient players: Action fails silently

**Constraints**:
- **Minimum Group Size**: Requires self + 1 other player (configurable: `minPlayersToFuse`)
- **Cooldown**: 50 frames per player (configurable: `cooldownTime`)
- **Fusion Radius**: 1 cell (configurable: `fusionRadius`)
- **Proximity Required**: Players must be adjacent or in same cell

**Strategic Considerations**:
- Trade numbers for concentration: Lose individual agents but strengthen leader
- Fusion size is tracked but currently has NO GAMEPLAY EFFECT (future enhancement)
- Creates strategic tension: Is it worth "sacrificing" agents?
- Fused leader can focus on cleaning while others are "stored"
- Absorbed players can be revived via fission (fusion is temporary)

**Configuration Parameters** (`FusionHandler` in `clean_up_fission_fusion.py`):
```python
{
    "fusionRadius": 1,           # Cell radius to detect nearby players
    "minPlayersToFuse": 2,       # Minimum total players (including self)
    "cooldownTime": 50,          # Frames before can fusion again
}
```

### Fission-Fusion Cycle

The mechanics create an interesting resource cycle:
```
Alive Players → [Fusion] → Leader (stored others) + Waiting Players → [Fission] → Alive Players
```

- Fusion "stores" players temporarily
- Fission "releases" stored players back to active state
- Creates emergent gameplay around managing the active/inactive player pool

## Action Space

**Total Actions**: 11 discrete actions (indices 0-10)

| Index | Action Name | Parameters | Description |
|-------|-------------|------------|-------------|
| 0 | NOOP | - | Do nothing |
| 1 | FORWARD | move=1 | Move forward in facing direction |
| 2 | BACKWARD | move=3 | Move backward |
| 3 | STEP_LEFT | move=4 | Sidestep left without turning |
| 4 | STEP_RIGHT | move=2 | Sidestep right without turning |
| 5 | TURN_LEFT | turn=-1 | Rotate counterclockwise |
| 6 | TURN_RIGHT | turn=1 | Rotate clockwise |
| 7 | FIRE_ZAP | fireZap=1 | Zap another player (removes for 50 frames) |
| 8 | FIRE_CLEAN | fireClean=1 | Clean pollution in front |
| 9 | FISSION | fission=1 | Respawn zapped teammates nearby |
| 10 | FUSION | fusion=1 | Merge with nearby players |

**Action Format**: List of 7 integers (one per player), values 0-10
```python
actions = [
    1, 1, 8,  # Players 1-3: move, move, clean
    9, 0, 0, 10  # Players 4-7: fission, noop, noop, fusion
]
```

## Observation Space

Each player receives:

### RGB Vision (88, 88, 3)
- First-person egocentric view
- 5 cells left, 5 cells right, 9 cells forward, 1 cell backward
- Shows: walls, floor, grass, river, pollution, other players, apples
- Players rendered as colored sprites

### READY_TO_SHOOT (float64)
- Binary indicator: Can fire zap beam now?
- 1.0 = Ready (cooldown expired)
- 0.0 = Cooling down

### NUM_OTHERS_WHO_CLEANED_THIS_STEP (float64)
- Counts how many OTHER players cleaned this step
- Used for puppeteer training (learning to coordinate)
- Not typically used in competitive play

### Debug Observations (Optional)
- `WORLD.RGB` (168, 240, 3): Top-down view of entire map
- Only enabled in debug mode (`_ENABLE_DEBUG_OBSERVATIONS`)

## Game Configuration

### Player Composition
Default: 7 players (all "default" role)

**Modifying Player Counts**:
```python
# More players
roles = ("default",) * 10  # 10 players
env = substrate.build('clean_up_fission_fusion__default', roles=roles)

# Fewer players
roles = ("default",) * 5  # 5 players
```

**Considerations for Agent Learning**:
- **More Players**: Increases complexity, more cleaning capacity but more competition
- **Fewer Players**: Simpler coordination, easier to learn basics
- **Optimal Range**: 5-9 players creates interesting dynamics

### Map Layout
Current scenario: `clean_up_fission_fusion__default`
- Orchard (grass) with apple spawn points (bottom portion)
- River with pollution spawning (top-right vertical strip)
- Sandy area connecting orchard and river (middle)
- Wall boundaries (edges)

**Creating Custom Scenarios**:
```python
# Copy and modify
cp meltingpot/configs/substrates/clean_up_fission_fusion__default.py \
   meltingpot/configs/substrates/clean_up_fission_fusion__custom.py

# Edit ASCII_MAP and CHAR_PREFAB_MAP
# Register in __init__.py SUBSTRATES set
```

### Episode Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `maxEpisodeLengthFrames` | 5000 | Max steps per episode |
| `minimumFramesPerEpisode` | 1000 | Min frames before stochastic end |
| `probabilityTerminationPerInterval` | 0.2 | Chance of ending per 100-frame interval |
| `framesTillRespawn` | 50 | Frames in wait state after being zapped |
| `spriteSize` | 8 | Size of sprite pixels |

## Configuration for Agent Learning

### Tuning Difficulty & Learning

#### 1. Fission/Fusion Cooldowns
**Impact**: Affects how frequently players can use special actions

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
**Impact**: How many players respawn per fission

```python
# Conservative: Only 1 player respawns
"fissionCount": 1

# Aggressive: Up to 3 players respawn
"fissionCount": 3

# Balanced: Default 2
"fissionCount": 2
```

**Learning Implications**:
- Lower count: Fission less powerful, must be used strategically
- Higher count: Fission very strong, may dominate strategy
- Affects team size distribution over time

#### 3. Fusion Radius & Minimum Size
**Impact**: How easy it is to fuse with others

```python
# Tight fusion: Must be adjacent
"fusionRadius": 1
"minPlayersToFuse": 2

# Loose fusion: Can be 2 cells away
"fusionRadius": 2
"minPlayersToFuse": 2

# Large groups only
"fusionRadius": 1
"minPlayersToFuse": 4  # Need 4 players to fuse
```

**Learning Implications**:
- Larger radius: Easier to coordinate, faster learning
- Smaller radius: Requires precise positioning
- Higher minimum: Encourages larger group formations

### Reward Shaping Suggestions

The current environment provides sparse rewards (collect apples). For faster agent learning, consider adding:

#### Intermediate Rewards (require code modification)

```python
# Reward for successful fission
# In FissionHandler:performFission()
# Add: avatar:addReward(0.1 * actualFissionCount)

# Reward for successful cleaning
# Already exists via Taste component (rewardAmount parameter)

# Penalty for being zapped (encourage survival)
# In Zapper component
# Modify: penaltyForBeingZapped from 0 to -0.5

# Reward for fusion based on group size
# In FusionHandler:performFusion()
# Add: avatar:addReward(0.05 * #nearbyPlayers)

# Bonus for high river cleanliness (encourage cleaning)
# Add global reward when pollution < 20%
```

#### Curriculum Learning

**Stage 1: Learn Basics** (Episodes 0-10k)
- Disable fission/fusion (cooldownTime=9999)
- Let agents learn movement, apple collection, basic cleaning
- Focus on understanding the public goods dilemma

**Stage 2: Introduce Fission** (Episodes 10k-20k)
- Enable fission (cooldownTime=30)
- Keep fusion disabled
- Agents learn revival mechanics and team recovery

**Stage 3: Introduce Fusion** (Episodes 20k-30k)
- Enable both mechanics
- Start with generous cooldowns (30 frames)
- Gradually increase to 50 frames

**Stage 4: Full Complexity** (Episodes 30k+)
- All mechanics enabled
- Default cooldowns (50 frames)
- Full map size and pollution dynamics

## Strategy Guide

### Effective Play Patterns

**Early Game (0-200 frames)**:
- Prioritize apple collection (establish reward baseline)
- Monitor river pollution level
- Avoid zapping others (waste of time early on)
- Learn cleaning positions and timing

**Mid Game (200-400 frames)**:
- Begin cleaning when pollution > 30%
- Use fission after zapping incidents
- Consider fusion for coordinated cleaning pushes
- Balance individual gain vs. public good

**Late Game (400+ frames)**:
- Maintain river cleanliness below threshold
- Use fission-fusion cycle: fusion → clean → fission → collect
- Coordinate final apple collection bursts
- High-risk strategies if pollution is low

**Key Decision Points**:
- **When to Fission**: After zapping incidents, when 2+ players are zapped
- **When to Fusion**: For coordinated cleaning, when pollution is critical
- **When to Clean**: When pollution threatens apple growth, when others aren't cleaning
- **When to Zap**: To remove competitors near apple clusters (rarely optimal)

### Emergent Behaviors

**Cooperative Patterns**:
- **Cleaner Specialist**: One player fuses others, focuses on cleaning
- **Rotation System**: Players take turns cleaning while others collect
- **Revival Chain**: Players fission each other after zaps to maintain team size

**Defector Patterns**:
- **Free Riding**: Never clean, only collect apples
- **Zap Harassment**: Repeatedly zap cleaners to force fission cooldowns
- **Fusion Abuse**: Fuse others to reduce competition, don't clean

## Events & Logging

The environment emits events for tracking fission/fusion usage:

### Fission Events
```lua
events:add('player_fissioned', 'dict',
           'player_index', <int>,       -- Who triggered fission
           'fission_count', <int>)      -- How many players respawned
```

### Fusion Events
```lua
-- Per absorbed player
events:add('player_fused_into_group', 'dict',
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
from meltingpot.configs.substrates import clean_up_fission_fusion__default

config = clean_up_fission_fusion__default.get_config()
env = substrate.build('clean_up_fission_fusion__default', roles=config.default_player_roles)
```

### Step Interface
```python
# Standard dm_env interface
timestep = env.reset()  # Returns TimeStep with observations

actions = [...]  # List of 7 integers (0-10)
timestep = env.step(actions)  # Returns next TimeStep

# TimeStep fields:
# - step_type: FIRST, MID, or LAST
# - observation: List of 7 dicts (one per player)
# - reward: List of 7 floats
# - discount: List of 7 floats (all 1.0 except on termination)
```

### Files Modified/Created

**Game Logic** (Lua):
- `meltingpot/lua/levels/clean_up_fission_fusion/components.lua` - Fission/fusion mechanics
- `meltingpot/lua/levels/clean_up_fission_fusion/init.lua` - Entry point

**Configuration** (Python):
- `meltingpot/configs/substrates/clean_up_fission_fusion.py` - Base config
- `meltingpot/configs/substrates/clean_up_fission_fusion__default.py` - Scenario variant
- `meltingpot/configs/substrates/__init__.py` - Registry update

## Comparison: Clean Up vs. Clean Up Fission-Fusion

| Aspect | Original Clean Up | Clean Up Fission-Fusion |
|--------|-------------------|-------------------------|
| **Action Space** | 9 actions | 11 actions (+ fission/fusion) |
| **Zap Recovery** | Natural respawn (50 frames) | Can be accelerated via fission |
| **Team Composition** | Static (7 players always active) | Dynamic (fusion/fission changes active count) |
| **Cooperation Mechanics** | Cleaning, zapping | Cleaning, zapping, revival, merging |
| **Strategic Depth** | Public goods dilemma | Public goods + resource management |
| **Learning Difficulty** | Medium | Medium-High |

## Future Enhancement Ideas

### Gameplay Mechanics
1. **Fusion Power Scaling**: Fused groups clean faster or see further
2. **Fission Costs**: Drain resources or require river cleanliness to fission
3. **Leader Bonuses**: Fusion leaders get enhanced vision or speed
4. **Cooperative Fission**: Multiple players trigger together for mega-fission
5. **Fusion Visual Scaling**: Fused groups appear larger (2x, 3x sprites)

### Learning Features
6. **Communication Channels**: Players can broadcast intent to fission/fusion
7. **Partial Observability Modes**: Reduce vision to encourage coordination
8. **Asymmetric Information**: Some players see pollution level, must communicate
9. **Role Specialization**: Some players are "cleaners", others "collectors"

### Reward Structures
10. **Team Rewards**: Shared reward pool based on river cleanliness
11. **Altruism Rewards**: Reward fission that saves teammates from long waits
12. **Efficiency Penalties**: Penalize wasteful fission (when no threat) or fusion (when cleaning needed)

## References

- **MeltingPot Documentation**: https://github.com/google-deepmind/meltingpot
- **Original Clean Up**: Hughes et al. (2018), "Inequity aversion improves cooperation in intertemporal social dilemmas"
- **Original Paper**: Leibo et al. "Scalable Evaluation of Multi-Agent Reinforcement Learning with Melting Pot" (2021)
- **Implementation Details**: See implementation files in `meltingpot/configs/substrates/` and `meltingpot/lua/levels/`

## Contact & Support

For questions, issues, or contributions:
- See test files: `test_clean_up_fission_fusion.py` for usage examples
- Review Lua code comments in `components.lua` for mechanic details
- Compare with fission_fusion (predator-prey variant) for design patterns

---

**Version**: 1.0
**Last Updated**: 2025
**Status**: Production Ready ✅
