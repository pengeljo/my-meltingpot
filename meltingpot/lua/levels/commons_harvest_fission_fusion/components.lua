--[[ Copyright 2022 DeepMind Technologies Limited.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    https://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
]]

local args = require 'common.args'
local class = require 'common.class'
local helpers = require 'common.helpers'
local set = require 'common.set'
local log = require 'common.log'
local events = require 'system.events'
local random = require 'system.random'
local tensor = require 'system.tensor'

local meltingpot = 'meltingpot.lua.modules.'
local component = require(meltingpot .. 'component')
local component_registry = require(meltingpot .. 'component_registry')


--[[ The `FissionHandler` component allows players to respawn zapped players nearby.
This creates a revival mechanism for cooperative gameplay. ]]
local FissionHandler = class.Class(component.Component)

function FissionHandler:__init__(kwargs)
  kwargs = args.parse(kwargs, {
      {'name', args.default('FissionHandler')},
      {'cooldownTime', args.default(50), args.positive},
      {'fissionCount', args.default(2), args.positive},
      {'spawnRadius', args.default(2), args.positive},
  })
  FissionHandler.Base.__init__(self, kwargs)

  self._config.cooldownTime = kwargs.cooldownTime
  self._config.fissionCount = kwargs.fissionCount
  self._config.spawnRadius = kwargs.spawnRadius
end

function FissionHandler:reset()
  self._coolingTimer = 0
  self._canFission = true
end

function FissionHandler:_findWaitingPlayers()
  -- Find other players that are in wait state (zapped/dead)
  -- These can be "recruited" to respawn nearby as part of fission
  local sim = self.gameObject.simulation
  local waitingPlayers = {}
  local avatar = self.gameObject:getComponent('Avatar')
  local numPlayers = sim:getNumPlayers()

  for i = 0, numPlayers - 1 do
    local otherAvatar = sim:getAvatarFromIndex(i + 1)
    if otherAvatar and otherAvatar ~= self.gameObject then
      local otherAvatarComponent = otherAvatar:getComponent('Avatar')
      if not otherAvatarComponent:isAlive() then
        table.insert(waitingPlayers, otherAvatar)
      end
    end
  end

  return waitingPlayers
end

function FissionHandler:_findNearbyEmptyPosition()
  -- Find a nearby empty position for respawning
  -- For simplicity, just return a position adjacent to the current player
  local transform = self.gameObject:getComponent('Transform')
  local myPos = transform:getPosition()

  -- Try adjacent positions (N, E, S, W)
  local offsets = {
    {0, -1},  -- North
    {1, 0},   -- East
    {0, 1},   -- South
    {-1, 0},  -- West
  }

  for _, offset in ipairs(offsets) do
    local testPos = {myPos[1] + offset[1], myPos[2] + offset[2]}
    -- For now, just use this position - collision detection will handle overlaps
    return testPos
  end

  -- Fallback to current position
  return myPos
end

function FissionHandler:performFission()
  if not self._canFission or self._coolingTimer > 0 then
    return false
  end

  local avatar = self.gameObject:getComponent('Avatar')

  -- Find waiting players that can be respawned as part of fission
  local waitingPlayers = self:_findWaitingPlayers()
  local actualFissionCount = math.min(self._config.fissionCount, #waitingPlayers)

  if actualFissionCount == 0 then
    -- No waiting players available to fission, so fission fails
    return false
  end

  -- Respawn waiting players nearby
  for i = 1, actualFissionCount do
    local playerToRespawn = waitingPlayers[i]
    local nearbyPos = self:_findNearbyEmptyPosition()

    -- Get the alive state for this specific player
    local playerAvatar = playerToRespawn:getComponent('Avatar')
    local playerAliveState = playerAvatar:getAliveState()

    -- Teleport the waiting player to nearby position
    -- teleport expects position as table {x, y} and orientation string
    playerToRespawn:teleport(nearbyPos, 'N')
    playerToRespawn:setState(playerAliveState)
  end

  -- Set cooldown
  self._coolingTimer = self._config.cooldownTime

  events:add('player_fissioned', 'dict',
             'player_index', avatar:getIndex(),
             'fission_count', actualFissionCount)

  return true
end

function FissionHandler:registerUpdaters(updaterRegistry)
  local updateCooldown = function()
    if self._coolingTimer > 0 then
      self._coolingTimer = self._coolingTimer - 1
    end
  end

  local checkFissionAction = function()
    local playerVolatileVariables = (
        self.gameObject:getComponent('Avatar'):getVolatileData())
    local actions = playerVolatileVariables.actions

    -- Check if fission action is triggered
    if actions['fission'] == 1 then
      self:performFission()
    end
  end

  updaterRegistry:registerUpdater{
      updateFn = updateCooldown,
      priority = 100,
  }

  updaterRegistry:registerUpdater{
      updateFn = checkFissionAction,
      priority = 145,
  }
end


--[[ The `FusionHandler` component allows nearby players to merge into a single,
larger agent with enhanced properties. ]]
local FusionHandler = class.Class(component.Component)

function FusionHandler:__init__(kwargs)
  kwargs = args.parse(kwargs, {
      {'name', args.default('FusionHandler')},
      {'fusionRadius', args.default(1), args.positive},
      {'minPlayersToFuse', args.default(2), args.positive},
      {'cooldownTime', args.default(50), args.positive},
  })
  FusionHandler.Base.__init__(self, kwargs)

  self._config.fusionRadius = kwargs.fusionRadius
  self._config.minPlayersToFuse = kwargs.minPlayersToFuse
  self._config.cooldownTime = kwargs.cooldownTime
end

function FusionHandler:reset()
  self._coolingTimer = 0
  self._fusionSize = 1  -- Track how many players have fused into this agent
end

function FusionHandler:getFusionSize()
  return self._fusionSize
end

function FusionHandler:setFusionSize(size)
  self._fusionSize = size
end

function FusionHandler:_findNearbyPlayers()
  -- Find nearby players to fuse with
  local sim = self.gameObject.simulation
  local myTransform = self.gameObject:getComponent('Transform')
  local myPos = myTransform:getPosition()
  local numPlayers = sim:getNumPlayers()

  local nearbyPlayers = {}

  for i = 0, numPlayers - 1 do
    local otherAvatar = sim:getAvatarFromIndex(i + 1)
    if otherAvatar and otherAvatar ~= self.gameObject then
      -- Check if alive
      local otherAvatarComponent = otherAvatar:getComponent('Avatar')
      if otherAvatarComponent:isAlive() then
        -- Check if nearby (within fusion radius)
        local otherTransform = otherAvatar:getComponent('Transform')
        local otherPos = otherTransform:getPosition()
        local dx = math.abs(myPos[1] - otherPos[1])
        local dy = math.abs(myPos[2] - otherPos[2])

        if dx <= self._config.fusionRadius and dy <= self._config.fusionRadius then
          table.insert(nearbyPlayers, otherAvatar)
        end
      end
    end
  end

  return nearbyPlayers
end

function FusionHandler:performFusion()
  if self._coolingTimer > 0 then
    return false
  end

  local nearbyPlayers = self:_findNearbyPlayers()

  if #nearbyPlayers + 1 < self._config.minPlayersToFuse then
    return false  -- Not enough players to fuse
  end

  local avatar = self.gameObject:getComponent('Avatar')

  -- Remove nearby players that are fusing
  for _, playerObject in ipairs(nearbyPlayers) do
    local playerAvatar = playerObject:getComponent('Avatar')
    local deadState = playerAvatar:getWaitState()
    playerObject:setState(deadState)

    events:add('player_fused_into_group', 'dict',
               'absorbed_player_index', playerAvatar:getIndex(),
               'fusion_leader_index', avatar:getIndex())
  end

  -- Increase fusion size of this agent
  self._fusionSize = self._fusionSize + #nearbyPlayers

  -- Set cooldown
  self._coolingTimer = self._config.cooldownTime

  events:add('fusion_completed', 'dict',
             'leader_player_index', avatar:getIndex(),
             'fusion_size', self._fusionSize)

  return true
end

function FusionHandler:registerUpdaters(updaterRegistry)
  local updateCooldown = function()
    if self._coolingTimer > 0 then
      self._coolingTimer = self._coolingTimer - 1
    end
  end

  local checkFusionAction = function()
    local playerVolatileVariables = (
        self.gameObject:getComponent('Avatar'):getVolatileData())
    local actions = playerVolatileVariables.actions

    -- Check if fusion action is triggered
    if actions['fusion'] == 1 then
      self:performFusion()
    end
  end

  updaterRegistry:registerUpdater{
      updateFn = updateCooldown,
      priority = 100,
  }

  updaterRegistry:registerUpdater{
      updateFn = checkFusionAction,
      priority = 145,
  }
end


local allComponents = {
  -- Fission-Fusion components.
  FissionHandler = FissionHandler,
  FusionHandler = FusionHandler,
}

component_registry.registerAllComponents(allComponents)

return allComponents
