#!/usr/bin/env python3
"""Test script to verify commons_harvest_fission_fusion substrate loads correctly."""

import sys

def test_import():
    """Test that the commons_harvest_fission_fusion config can be imported."""
    print("Testing import of commons_harvest_fission_fusion config...")
    try:
        from meltingpot.configs.substrates import commons_harvest_fission_fusion
        print("✓ Successfully imported commons_harvest_fission_fusion module")
        return True
    except Exception as e:
        print(f"✗ Failed to import: {e}")
        return False

def test_get_config():
    """Test that the config can be retrieved."""
    print("\nTesting get_config()...")
    try:
        from meltingpot.configs.substrates import commons_harvest_fission_fusion
        config = commons_harvest_fission_fusion.get_config()
        print(f"✓ Successfully got config")
        print(f"  - Action set length: {len(config.action_set)}")
        print(f"  - Valid roles: {config.valid_roles}")

        # Check for fission/fusion actions
        has_fission = any('fission' in str(action) for action in config.action_set)
        has_fusion = any('fusion' in str(action) for action in config.action_set)

        if has_fission and has_fusion:
            print("✓ Fission and fusion actions found in action set")
        else:
            print(f"✗ Missing actions - fission: {has_fission}, fusion: {has_fusion}")
            return False

        return True
    except Exception as e:
        print(f"✗ Failed to get config: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_get_config_from_registry():
    """Test that the substrate can be retrieved from the registry."""
    print("\nTesting substrate registry...")
    try:
        from meltingpot.configs import substrates

        if 'commons_harvest_fission_fusion__open' not in substrates.SUBSTRATES:
            print("✗ 'commons_harvest_fission_fusion__open' not found in SUBSTRATES registry")
            return False

        print("✓ 'commons_harvest_fission_fusion__open' found in SUBSTRATES registry")

        # Try to get the config
        config = substrates.get_config('commons_harvest_fission_fusion__open')
        print("✓ Successfully retrieved config from registry")

        return True
    except Exception as e:
        print(f"✗ Failed to get config from registry: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_build_substrate():
    """Test that the substrate can be built."""
    print("\nTesting substrate build...")
    try:
        from meltingpot.configs.substrates import commons_harvest_fission_fusion__open

        config = commons_harvest_fission_fusion__open.get_config()
        roles = config.default_player_roles

        print(f"  - Default roles: {roles}")
        print(f"  - Number of players: {len(roles)}")

        # Try to build the substrate settings
        substrate_settings = commons_harvest_fission_fusion__open.build(config=config, roles=roles)

        print("✓ Successfully built substrate settings")
        print(f"  - Level name: {substrate_settings.get('levelName')}")
        print(f"  - Number of players: {substrate_settings.get('numPlayers')}")

        return True
    except Exception as e:
        print(f"✗ Failed to build substrate: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests."""
    print("=" * 60)
    print("Commons Harvest Fission-Fusion Substrate Configuration Tests")
    print("=" * 60)

    tests = [
        test_import,
        test_get_config,
        test_get_config_from_registry,
        test_build_substrate,
    ]

    results = []
    for test in tests:
        result = test()
        results.append(result)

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
