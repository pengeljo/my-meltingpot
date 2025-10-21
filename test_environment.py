#!/usr/bin/env python3
"""Test script to instantiate and run the fission_fusion environment."""

import sys
import numpy as np

def test_environment_creation():
    """Test that the fission_fusion environment can be created."""
    print("Testing environment creation...")
    try:
        from meltingpot import substrate
        from meltingpot.configs.substrates import fission_fusion__open

        # Get default roles from config
        config = fission_fusion__open.get_config()
        roles = config.default_player_roles

        print(f"  - Creating environment with {len(roles)} players")
        print(f"  - Roles: {roles}")

        env = substrate.build('fission_fusion__open', roles=roles)
        print("✓ Successfully created fission_fusion__open environment")
        print(f"  - Environment type: {type(env)}")

        return True, env
    except Exception as e:
        print(f"✗ Failed to create environment: {e}")
        import traceback
        traceback.print_exc()
        return False, None

def test_environment_reset(env):
    """Test that the environment can be reset."""
    print("\nTesting environment reset...")
    try:
        timestep = env.reset()
        print("✓ Successfully reset environment")
        print(f"  - Timestep type: {type(timestep)}")
        print(f"  - Number of players: {len(timestep.observation)}")

        # Check observations
        if timestep.observation:
            first_obs = timestep.observation[0]
            print(f"  - First player observation keys: {list(first_obs.keys())}")
            if 'RGB' in first_obs:
                print(f"  - RGB observation shape: {first_obs['RGB'].shape}")
            if 'STAMINA' in first_obs:
                print(f"  - STAMINA observation: {first_obs['STAMINA']}")

        return True, timestep
    except Exception as e:
        print(f"✗ Failed to reset environment: {e}")
        import traceback
        traceback.print_exc()
        return False, None

def test_action_space(env):
    """Test the action space."""
    print("\nTesting action space...")
    try:
        # Get action spec from config
        from meltingpot.configs.substrates import fission_fusion__open
        config = fission_fusion__open.get_config()

        print(f"✓ Action set has {len(config.action_set)} actions")
        print("  Actions:")
        for i, action in enumerate(config.action_set):
            action_names = []
            if action.get('move'): action_names.append(f"move={action['move']}")
            if action.get('turn'): action_names.append(f"turn={action['turn']}")
            if action.get('interact'): action_names.append('interact')
            if action.get('fission'): action_names.append('FISSION')
            if action.get('fusion'): action_names.append('FUSION')

            action_str = ', '.join(action_names) if action_names else 'NOOP'
            print(f"    [{i}] {action_str}")

        return True
    except Exception as e:
        print(f"✗ Failed to check action space: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_environment_step(env):
    """Test that the environment can step."""
    print("\nTesting environment step...")
    try:
        timestep = env.reset()
        num_players = len(timestep.observation)

        # Create random actions for all players
        # Action 0 is NOOP, let's try some movement and fission/fusion
        actions = []
        for i in range(num_players):
            if i % 3 == 0:
                actions.append(8)  # FISSION action
            elif i % 3 == 1:
                actions.append(9)  # FUSION action
            else:
                actions.append(1)  # FORWARD action

        timestep = env.step(actions)
        print("✓ Successfully stepped environment")
        print(f"  - Timestep type: {timestep.step_type}")
        print(f"  - Number of rewards: {len(timestep.reward)}")
        if timestep.reward:
            print(f"  - Rewards: {timestep.reward}")

        return True
    except Exception as e:
        print(f"✗ Failed to step environment: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_multiple_steps(env, num_steps=10):
    """Test running the environment for multiple steps."""
    print(f"\nTesting {num_steps} environment steps...")
    try:
        timestep = env.reset()
        num_players = len(timestep.observation)

        for step in range(num_steps):
            # Random actions
            actions = [np.random.randint(0, 10) for _ in range(num_players)]
            timestep = env.step(actions)

        print(f"✓ Successfully ran {num_steps} steps")
        print(f"  - Final rewards: {timestep.reward}")

        return True
    except Exception as e:
        print(f"✗ Failed during multi-step test: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all environment tests."""
    print("=" * 60)
    print("Fission-Fusion Environment Tests")
    print("=" * 60)

    results = []

    # Test 1: Create environment
    success, env = test_environment_creation()
    results.append(success)

    if not success or env is None:
        print("\n✗ Cannot continue without environment")
        return 1

    # Test 2: Reset environment
    success, timestep = test_environment_reset(env)
    results.append(success)

    # Test 3: Check action space
    success = test_action_space(env)
    results.append(success)

    # Test 4: Step environment
    success = test_environment_step(env)
    results.append(success)

    # Test 5: Multiple steps
    success = test_multiple_steps(env, num_steps=10)
    results.append(success)

    # Close environment
    try:
        env.close()
        print("\n✓ Successfully closed environment")
    except:
        pass

    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Passed: {passed}/{total}")

    if passed == total:
        print("\n✓ All tests passed!")
        return 0
    else:
        print(f"\n✗ {total - passed} test(s) failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())
