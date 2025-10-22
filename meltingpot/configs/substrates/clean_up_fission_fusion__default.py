# Copyright 2022 DeepMind Technologies Limited.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Configuration for clean_up_fission_fusion__default.

See clean_up_fission_fusion.py for a detailed description applicable to all
clean_up_fission_fusion substrates.

This is the standard Clean Up environment with fission-fusion mechanics added.
Players can now:
- FISSION: Respawn zapped teammates nearby for faster recovery
- FUSION: Merge with nearby players to form consolidated groups

These mechanics create new strategic dimensions:
- Players can recover from zaps more quickly by using fission
- Players can coordinate tightly by fusing together
- The tension between individual action and group coordination is heightened

The public goods dilemma remains: players must balance apple collection with
river cleaning, but now they can also manage team composition through
fission and fusion.
"""

from meltingpot.configs.substrates import clean_up_fission_fusion as base_config
from meltingpot.utils.substrates import specs
from ml_collections import config_dict

build = base_config.build

# Use the same map as original clean_up
ASCII_MAP = base_config.ASCII_MAP
CHAR_PREFAB_MAP = base_config.CHAR_PREFAB_MAP


def get_config():
  """Default configuration."""
  config = base_config.get_config()

  # Override the map layout settings (using base config values)
  config.layout = config_dict.ConfigDict()
  config.layout.ascii_map = ASCII_MAP
  config.layout.char_prefab_map = CHAR_PREFAB_MAP

  # The specs of the environment (from a single-agent perspective).
  config.timestep_spec = specs.timestep({
      "RGB": specs.OBSERVATION["RGB"],
      "READY_TO_SHOOT": specs.OBSERVATION["READY_TO_SHOOT"],
      # Global switching signals for puppeteers.
      "NUM_OTHERS_WHO_CLEANED_THIS_STEP": specs.float64(),
      # Debug only (do not use the following observations in policies).
      "WORLD.RGB": specs.rgb(168, 240),
  })

  # The roles assigned to each player (all default role in clean_up).
  config.default_player_roles = ("default",) * 7

  return config
