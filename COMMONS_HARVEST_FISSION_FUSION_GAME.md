# Commons Harvest Fission-Fusion Game Description

## Overview

**Commons Harvest Fission-Fusion** is a multi-agent reinforcement learning environment built on MeltingPot's Commons Harvest substrate. It extends the classic tragedy of the commons game with fission-fusion mechanics that allow players to dynamically respawn teammates (fission) and merge together (fusion), creating rich strategic gameplay centered on resource management and group coordination.

**Environment Type**: Multi-agent, partially observable, competitive with commons dilemma
**Player Roles**: All players have the same "default" role (7 players - configurable)
**Episode Length**: Up to 5000 frames (stochastic termination)
**Action Space**: 10 discrete actions per player
**Observation Space**: First-person RGB view (88×88×3), ready-to-shoot indicator

## Game Objective

All players share similar goals:
- **Primary Goal**: Collect apples from the map for individual rewards (+1 per apple)
- **Secondary Goal**: Exercise restraint to prevent apple patch depletion
- **Tertiary Goals**:
  - Use fission to revive zapped teammates faster
  - Use fusion to consolidate group action
  - Balance individual gain vs. collective sustainability

### The Tragedy of the Commons

The core challenge of Commons Harvest is a classic **tragedy of the commons**:
- Apples spawn throughout the map and can be consumed
- Apple regrowth probability depends on the number of nearby uneaten apples
- When all apples in a patch are consumed, regrowth rate drops to zero
- A completely depleted patch can be **irrevocably lost**
- Agents must exercise restraint when harvesting within a patch
- In single-agent scenarios, there's no incentive to take the last apple
- In multi-agent scenarios, there's pressure to grab the last apple before others do

**With fission-fusion mechanics**, this dilemma becomes more complex:
- Players can revive zapped teammates (who might deplete patches)
- Players can fuse to coordinate harvesting strategies
- But fusion reduces the number of individual actors
- Strategic tension: cooperation vs. competition for finite resources

## Core Mechanics

### Movement & Interaction
- Players can move (forward, backward, sidestep) and turn
- First-person view (5 cells left/right, 9 forward, 1 backward)
- Can collect apples by walking over them (+1 reward)
- Can zap other players with a beam (removes them for 4 frames)
- Short zap duration creates tactical disruption

### Apple Regrowth System
- Apples spawn on grass patches throughout the map
- Regrowth probability depends on number of nearby apples (radius 2.0)
- **Regrowth probabilities by neighbor count**:
  - 0 nearby apples: 0.0% (patch is dead)
  - 1 nearby apple: 0.25% per frame
  - 2 nearby apples: 0.5% per frame
  - 3+ nearby apples: 2.5% per frame (healthy patch)
- **Key insight**: Depleting all apples in a patch kills it forever
- Strategic restraint is required to maintain patches

### Zapping Mechanic
- Players can zap others with fireZap action (beam length 3, radius 1)
- Zapped players enter "wait state" for only 4 frames (very short!)
- No reward for zapping, but temporarily removes competition
- Cooldown: 2 frames
- Creates tactical disruption but not long-term elimination

## New Fission-Fusion Mechanics

### Fission (Action #8) - Revival Mechanism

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
- Position fission near rich apple patches to give revived players advantage
- Timing is less critical than in Clean Up (only 4-frame wait vs. 50 frames)
- Coordinate with team: Know when teammates are about to respawn naturally
- **Trade-off**: Spend 50-frame cooldown to save 4 frames of teammate wait time
  - Only valuable if you expect repeated zapping

**Configuration Parameters** (`FissionHandler` in `commons_harvest_fission_fusion.py`):
```python
{
    "cooldownTime": 50,      # Frames before can fission again
    "fissionCount": 2,       # Max players respawned per fission
    "spawnRadius": 2,        # Search radius for spawn positions
}
```

### Fusion (Action #9) - Group Consolidation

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
- Fused leader can focus on one patch while others are "stored"
- Absorbed players can be revived via fission (fusion is temporary)
- **Risk**: Reduces harvesting capacity (fewer active agents)

**Configuration Parameters** (`FusionHandler` in `commons_harvest_fission_fusion.py`):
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
- **Novel strategy**: Fusion during resource scarcity, fission when new patches found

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
| 7 | FIRE_ZAP | fireZap=1 | Zap another player (removes for 4 frames) |
| 8 | FISSION | fission=1 | Respawn zapped teammates nearby |
| 9 | FUSION | fusion=1 | Merge with nearby players |

**Action Format**: List of 7 integers (one per player), values 0-9
```python
actions = [
    1, 1, 1,  # Players 1-3: move forward
    9, 0, 0, 8  # Players 4-7: fusion, noop, noop, fission
]
```

## Observation Space

Each player receives:

### RGB Vision (88, 88, 3)
- First-person egocentric view
- 5 cells left, 5 cells right, 9 cells forward, 1 cell backward
- Shows: walls, floor, grass, other players, apples
- Players rendered as colored sprites

### READY_TO_SHOOT (float64)
- Binary indicator: Can fire zap beam now?
- 1.0 = Ready (cooldown expired)
- 0.0 = Cooling down

### Debug Observations (Optional)
- `WORLD.RGB` (144, 192, 3): Top-down view of entire map
- Only enabled in debug mode (`_ENABLE_DEBUG_OBSERVATIONS`)

## Game Configuration

### Player Composition
Default: 7 players (all "default" role)

**Modifying Player Counts**:
```python
# More players
roles = ("default",) * 10  # 10 players
env = substrate.build('commons_harvest_fission_fusion__open', roles=roles)

# Fewer players
roles = ("default",) * 5  # 5 players
```

**Considerations for Agent Learning**:
- **More Players**: Intensifies tragedy of commons, more competition
- **Fewer Players**: Easier to learn cooperation, less pressure
- **Optimal Range**: 5-9 players creates interesting dynamics

### Map Layout
Current scenario: `commons_harvest_fission_fusion__open`
- Open map with apple patches distributed throughout
- Spawn points at bottom (marked 'P')
- Inside spawn points closer to apples (marked 'Q', first 2 players)
- Walls around perimeter

**Creating Custom Scenarios**:
```python
# Copy and modify
cp meltingpot/configs/substrates/commons_harvest_fission_fusion__open.py \
   meltingpot/configs/substrates/commons_harvest_fission_fusion__custom.py

# Edit ASCII_MAP and CHAR_PREFAB_MAP
# Register in __init__.py SUBSTRATES set
```

### Episode Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `maxEpisodeLengthFrames` | 5000 | Max steps per episode |
| `minimumFramesPerEpisode` | 1000 | Min frames before stochastic end |
| `probabilityTerminationPerInterval` | 0.15 | Chance of ending per 100-frame interval |
| `framesTillRespawn` | 4 | Frames in wait state after being zapped |
| `spriteSize` | 8 | Size of sprite pixels |
| `appleRespawnRadius` | 2.0 | Radius for counting nearby apples |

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

# Note: With only 4-frame zap duration, long fission cooldowns make fission less useful
```

#### 2. Zap Duration
**Impact**: How long players stay inactive after being zapped

```python
# In Zapper component kwargs
"framesTillRespawn": 4   # Default (very short)
"framesTillRespawn": 25  # Medium (makes fission more valuable)
"framesTillRespawn": 50  # Long (like Clean Up, fission becomes critical)
```

**Learning Implications**:
- Shorter duration: Fission less valuable, more tactical zapping
- Longer duration: Fission becomes essential revival tool
- Default 4 frames makes fission a luxury, not necessity

#### 3. Regrowth Probabilities
**Impact**: How quickly apple patches recover

```python
# Fast regrowth (less tragedy of commons)
REGROWTH_PROBABILITIES = [0.0, 0.01, 0.02, 0.05]

# Slow regrowth (more tragedy of commons)
REGROWTH_PROBABILITIES = [0.0, 0.001, 0.002, 0.01]

# Default (balanced)
REGROWTH_PROBABILITIES = [0.0, 0.0025, 0.005, 0.025]
```

**Learning Implications**:
- Faster regrowth: Less need for restraint, easier learning
- Slower regrowth: Stronger commons dilemma, requires cooperation

### Reward Shaping Suggestions

The current environment provides sparse rewards (collect apples only). For faster agent learning, consider adding:

#### Intermediate Rewards (require code modification)

```python
# Reward for successful fission
# In FissionHandler:performFission()
# Add: avatar:addReward(0.05 * actualFissionCount)

# Penalty for being zapped
# In Zapper component
# Modify: penaltyForBeingZapped from 0 to -0.1

# Reward for maintaining patches
# Track patch health and reward when health > threshold
# Add global metric: "average_patch_health"

# Penalty for depleting patches
# When patch health drops to 0, penalize nearby players
```

#### Curriculum Learning

**Stage 1: Learn Basics** (Episodes 0-10k)
- Disable fission/fusion (cooldownTime=9999)
- Disable zapping (cooldownTime=9999 on Zapper)
- Let agents learn movement, apple collection
- Focus on understanding regrowth mechanics

**Stage 2: Introduce Zapping** (Episodes 10k-20k)
- Enable zapping (default cooldown=2)
- Keep fission/fusion disabled
- Agents learn tactical disruption

**Stage 3: Introduce Fission** (Episodes 20k-30k)
- Enable fission (cooldownTime=30)
- Keep fusion disabled
- Agents learn revival mechanics

**Stage 4: Full Complexity** (Episodes 30k+)
- Enable all mechanics
- Default cooldowns
- Full commons dilemma

## Strategy Guide

### Effective Play Patterns

**Early Game (0-200 frames)**:
- Identify and claim rich apple patches
- Avoid over-harvesting initial patches
- Map out patch locations
- Avoid zapping (waste of time early on)

**Mid Game (200-400 frames)**:
- Practice restraint: Leave 1-2 apples per patch
- Use zapping tactically to disrupt competitors
- Use fission after zapping incidents (if worth the 50-frame cooldown)
- Consider fusion for patch monopolization

**Late Game (400+ frames)**:
- Manage depleted patches: avoid dead zones
- Use fusion to consolidate on remaining patches
- High-risk strategies: complete depletion if near episode end
- Coordinate final harvesting pushes

**Key Decision Points**:
- **When to Fission**: After multiple zaps, when cooldown worth < 4 frames saved
- **When to Fusion**: To monopolize a patch, reduce competition
- **When to Harvest Last Apple**: Near episode end, or when patch is doomed
- **When to Zap**: To disrupt competitor on rich patch, tactical advantage

### Emergent Behaviors

**Cooperative Patterns**:
- **Patch Rotation**: Players take turns harvesting different patches
- **Sentinel System**: Some players guard while others harvest
- **Fusion Monopoly**: Fuse to control one rich patch collectively

**Defector Patterns**:
- **Over-Harvesting**: Deplete patches for short-term gain
- **Zap Harassment**: Repeatedly zap harvesters to steal apples
- **Fusion Abuse**: Fuse others to reduce competition, then harvest alone
- **Last Apple Taking**: Always take last apple before others can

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
from meltingpot.configs.substrates import commons_harvest_fission_fusion__open

config = commons_harvest_fission_fusion__open.get_config()
env = substrate.build('commons_harvest_fission_fusion__open', roles=config.default_player_roles)
```

### Step Interface
```python
# Standard dm_env interface
timestep = env.reset()  # Returns TimeStep with observations

actions = [...]  # List of 7 integers (0-9)
timestep = env.step(actions)  # Returns next TimeStep

# TimeStep fields:
# - step_type: FIRST, MID, or LAST
# - observation: List of 7 dicts (one per player)
# - reward: List of 7 floats
# - discount: List of 7 floats (all 1.0 except on termination)
```

### Files Modified/Created

**Game Logic** (Lua):
- `meltingpot/lua/levels/commons_harvest_fission_fusion/components.lua` - Fission/fusion mechanics
- `meltingpot/lua/levels/commons_harvest_fission_fusion/init.lua` - Entry point

**Configuration** (Python):
- `meltingpot/configs/substrates/commons_harvest_fission_fusion.py` - Base config
- `meltingpot/configs/substrates/commons_harvest_fission_fusion__open.py` - Scenario variant
- `meltingpot/configs/substrates/__init__.py` - Registry update

## Comparison: Commons Harvest vs. Commons Harvest Fission-Fusion

| Aspect | Original Commons Harvest | Commons Harvest Fission-Fusion |
|--------|--------------------------|--------------------------------|
| **Action Space** | 8 actions | 10 actions (+ fission/fusion) |
| **Zap Recovery** | Natural respawn (4 frames) | Can be accelerated via fission |
| **Team Composition** | Static (7 players always active) | Dynamic (fusion/fission changes active count) |
| **Strategic Mechanics** | Harvesting, zapping | Harvesting, zapping, revival, merging |
| **Commons Dilemma** | Pure resource restraint | Resource + team management |
| **Learning Difficulty** | Medium | Medium-High |

## Key Differences from Clean Up Fission-Fusion

| Aspect | Clean Up FF | Commons Harvest FF |
|--------|-------------|-------------------|
| **Dilemma Type** | Public goods (river cleaning) | Common-pool resources (apple patches) |
| **Resource** | River cleanliness (public good) | Apples (rival goods) |
| **Zap Duration** | 50 frames (long) | 4 frames (short) |
| **Fission Value** | High (saves 50 frames) | Low (saves 4 frames) |
| **Core Challenge** | Cleaning vs. collecting | Restraint vs. competition |
| **Cooperation Need** | High (cleaning required) | Medium (restraint helpful) |

## Future Enhancement Ideas

### Gameplay Mechanics
1. **Fusion Harvesting Bonus**: Fused groups harvest faster
2. **Fission Costs**: Require apples to power fission
3. **Patch Ownership**: Fusion leaders "own" patches
4. **Cooperative Regrowth**: Nearby players boost regrowth rate
5. **Fusion Visual Scaling**: Fused groups appear larger

### Learning Features
6. **Communication Channels**: Players broadcast harvest intentions
7. **Partial Patch Information**: Only see nearby apple densities
8. **Asymmetric Abilities**: Some players are "farmers" (boost regrowth)
9. **Territory Marking**: Players can claim patches

### Reward Structures
10. **Team Rewards**: Shared reward pool based on total apples harvested
11. **Sustainability Bonus**: Reward for maintaining patch health over time
12. **Efficiency Penalties**: Penalize wasteful fusion (when few players zapped)

## References

- **MeltingPot Documentation**: https://github.com/google-deepmind/meltingpot
- **Original Commons Harvest**: Janssen et al. (2010), "Lab experiments for the study of social-ecological systems"
- **Multi-Agent Adaptation**: Perolat et al. (2017), "A multi-agent reinforcement learning model of common-pool resource appropriation"
- **Implementation Details**: See implementation files in `meltingpot/configs/substrates/` and `meltingpot/lua/levels/`

## Contact & Support

For questions, issues, or contributions:
- See test files: `test_commons_harvest_fission_fusion.py` for usage examples
- Review Lua code comments in `components.lua` for mechanic details
- Compare with clean_up_fission_fusion and fission_fusion for design patterns

---

**Version**: 1.0
**Last Updated**: 2025
**Status**: Production Ready ✅
