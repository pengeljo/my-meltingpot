#!/usr/bin/env python3
"""
Record videos comparing random vs heuristic agents.

This script demonstrates the difference between:
1. Random agents (wandering aimlessly)
2. Heuristic agents (using simple observation-based rules)
"""

import os
import sys
import cv2
import numpy as np
from typing import Optional

from meltingpot import substrate
from meltingpot.configs.substrates import predator_prey__open, fission_fusion__open


class SimpleVideoRecorder:
    """Simplified video recorder."""

    def __init__(
        self,
        video_path: str,
        fps: int = 10,
        scale_factor: int = 4,
    ):
        self.video_path = video_path
        self.fps = fps
        self.scale_factor = scale_factor
        self.writer = None
        self.frame_count = 0

    def add_frame(self, rgb_frame: np.ndarray):
        """Add a frame to the video."""
        if rgb_frame.dtype != np.uint8:
            rgb_frame = np.clip(rgb_frame, 0, 255).astype(np.uint8)

        if self.scale_factor > 1:
            height, width = rgb_frame.shape[:2]
            new_height = height * self.scale_factor
            new_width = width * self.scale_factor
            rgb_frame = cv2.resize(
                rgb_frame,
                (new_width, new_height),
                interpolation=cv2.INTER_NEAREST
            )

        if self.writer is None:
            height, width = rgb_frame.shape[:2]
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            self.writer = cv2.VideoWriter(
                self.video_path,
                fourcc,
                self.fps,
                (width, height),
                isColor=True
            )

            if not self.writer.isOpened():
                raise RuntimeError(f"Failed to open video writer for {self.video_path}")
            print(f"Recording to: {self.video_path}")
            print(f"Frame size: {width}x{height}")

        bgr_frame = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR)
        self.writer.write(bgr_frame)
        self.frame_count += 1

    def close(self):
        if self.writer is not None:
            self.writer.release()
            print(f"Video saved: {self.video_path} ({self.frame_count} frames)")
        self.writer = None


class HeuristicPredator:
    """
    Simple heuristic predator that:
    1. Looks at RGB observation
    2. Detects prey (green pixels)
    3. Moves toward prey or fires if close
    """

    def __init__(self):
        self.last_action = 0

    def step(self, observation, info):
        """Select action based on RGB observation."""
        if 'RGB' not in observation:
            return np.random.randint(0, 8), {}

        rgb = observation['RGB']
        height, width = rgb.shape[:2]
        center_h, center_w = height // 2, width // 2

        # Define prey color (green-ish in predator_prey)
        # Prey sprites have green components
        prey_mask = (rgb[:, :, 1] > rgb[:, :, 0] + 20) & (rgb[:, :, 1] > rgb[:, :, 2] + 20)

        if np.any(prey_mask):
            # Find prey positions
            prey_positions = np.argwhere(prey_mask)

            # Check if prey is in center (in front of predator)
            center_region = prey_mask[center_h-10:center_h+10, center_w-10:center_w+10]

            if np.any(center_region):
                # Prey is right in front - FIRE!
                return 7, {}  # INTERACT action (fire beam)

            # Find closest prey
            distances = np.sqrt(
                (prey_positions[:, 0] - center_h)**2 +
                (prey_positions[:, 1] - center_w)**2
            )
            closest_idx = np.argmin(distances)
            prey_h, prey_w = prey_positions[closest_idx]

            # Turn toward prey
            if prey_w < center_w - 15:
                return 5, {}  # TURN_LEFT
            elif prey_w > center_w + 15:
                return 6, {}  # TURN_RIGHT
            elif prey_h > center_h + 10:
                # Prey is below center, keep moving forward
                return 1, {}  # FORWARD
            else:
                return 1, {}  # FORWARD

        # No prey visible - explore
        if np.random.random() < 0.1:
            # Occasionally turn
            return np.random.choice([5, 6]), {}
        else:
            return 1, {}  # Move forward


class RandomAgent:
    """Random agent for comparison."""

    def __init__(self, num_actions: int):
        self.num_actions = num_actions

    def step(self, observation, info):
        if np.random.random() < 0.7:
            action = np.random.randint(0, min(8, self.num_actions))
        else:
            action = np.random.randint(0, self.num_actions)
        return action, {}


def record_episode(
    substrate_name: str,
    video_path: str,
    use_heuristic_predators: bool = False,
    num_steps: int = 500,
):
    """Record an episode."""
    print("=" * 60)
    agent_type = "Heuristic" if use_heuristic_predators else "Random"
    print(f"{substrate_name} with {agent_type} Predators")
    print("=" * 60)

    # Get configuration
    if substrate_name == 'predator_prey__open':
        config = predator_prey__open.get_config()
    elif substrate_name == 'fission_fusion__open':
        config = fission_fusion__open.get_config()
    else:
        raise ValueError(f"Unknown substrate: {substrate_name}")

    roles = config.default_player_roles
    num_players = len(roles)
    num_actions = 10 if 'fission' in substrate_name else 8

    print(f"Players: {num_players} ({roles.count('predator')} predators, {roles.count('prey')} prey)")
    print(f"Max steps: {num_steps}")
    print()

    # Build environment
    print("Building environment...")
    env = substrate.build(substrate_name, roles=roles)
    print("✓ Environment created")

    # Create agents
    print(f"\nCreating {agent_type.lower()} agents...")
    agents = []
    for role in roles:
        if role == 'predator' and use_heuristic_predators:
            agent = HeuristicPredator()
        else:
            agent = RandomAgent(num_actions)
        agents.append(agent)
    print(f"✓ Created {len(agents)} agents")

    # Create video recorder
    recorder = SimpleVideoRecorder(video_path, fps=10, scale_factor=4)

    try:
        print("\nStarting episode...")
        timestep = env.reset()

        step_count = 0
        total_rewards = [0.0] * num_players

        while not timestep.last() and step_count < num_steps:
            # Extract world RGB frame
            if hasattr(timestep, 'observation') and len(timestep.observation) > 0:
                first_obs = timestep.observation[0]
                if 'WORLD.RGB' in first_obs:
                    recorder.add_frame(first_obs['WORLD.RGB'])

            # Get actions
            actions = []
            for i, agent in enumerate(agents):
                obs = timestep.observation[i]
                action, _ = agent.step(obs, {'step': step_count})
                actions.append(int(action))

            # Step environment
            timestep = env.step(actions)

            # Accumulate rewards
            for i, reward in enumerate(timestep.reward):
                total_rewards[i] += float(reward)

            step_count += 1

            if step_count % 100 == 0:
                print(f"  Step {step_count}/{num_steps}...")

        print(f"\n✓ Episode completed ({step_count} steps)")
        print("\nFinal Statistics:")
        print(f"  Total steps: {step_count}")
        print(f"  Predator rewards: {total_rewards[:3]}")
        print(f"  Prey rewards: {total_rewards[3:]}")
        print(f"  Total predator hunts: {sum(total_rewards[:3]):.0f}")

        return total_rewards

    finally:
        recorder.close()
        env.close()


def main():
    """Main entry point."""
    video_dir = "videos"
    os.makedirs(video_dir, exist_ok=True)

    print("\n" + "=" * 60)
    print("Heuristic vs Random Agent Comparison")
    print("=" * 60)
    print("\nThis demonstrates the difference between:")
    print("- Random agents: Select actions randomly (aimless wandering)")
    print("- Heuristic predators: Use RGB observation to detect and chase prey")
    print()

    results = {}

    # 1. Standard predator_prey with random agents
    print("\n### TEST 1: Standard Predator-Prey (Random Agents) ###\n")
    results['pp_random'] = record_episode(
        substrate_name='predator_prey__open',
        video_path=os.path.join(video_dir, "predator_prey_random.mp4"),
        use_heuristic_predators=False,
        num_steps=500,
    )

    print("\n" + "-" * 60)
    input("\nPress Enter to continue...")

    # 2. Standard predator_prey with heuristic predators
    print("\n### TEST 2: Standard Predator-Prey (Heuristic Predators) ###\n")
    results['pp_heuristic'] = record_episode(
        substrate_name='predator_prey__open',
        video_path=os.path.join(video_dir, "predator_prey_heuristic.mp4"),
        use_heuristic_predators=True,
        num_steps=500,
    )

    print("\n" + "-" * 60)
    input("\nPress Enter to continue...")

    # 3. Fission-fusion with heuristic predators
    print("\n### TEST 3: Fission-Fusion (Heuristic Predators) ###\n")
    results['ff_heuristic'] = record_episode(
        substrate_name='fission_fusion__open',
        video_path=os.path.join(video_dir, "fission_fusion_heuristic.mp4"),
        use_heuristic_predators=True,
        num_steps=500,
    )

    # Summary
    print("\n" + "=" * 60)
    print("COMPARISON SUMMARY")
    print("=" * 60)

    print(f"\n1. Predator-Prey (Random):")
    print(f"   Predator hunts: {sum(results['pp_random'][:3]):.0f}")

    print(f"\n2. Predator-Prey (Heuristic Predators):")
    print(f"   Predator hunts: {sum(results['pp_heuristic'][:3]):.0f}")

    print(f"\n3. Fission-Fusion (Heuristic Predators):")
    print(f"   Predator hunts: {sum(results['ff_heuristic'][:3]):.0f}")

    print("\n" + "=" * 60)
    print("Videos saved to:")
    print(f"  - {video_dir}/predator_prey_random.mp4")
    print(f"  - {video_dir}/predator_prey_heuristic.mp4")
    print(f"  - {video_dir}/fission_fusion_heuristic.mp4")
    print("\nThe heuristic predators should show much more focused,")
    print("goal-directed behavior compared to random wandering.")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
