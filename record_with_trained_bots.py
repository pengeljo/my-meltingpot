#!/usr/bin/env python3
"""
Record videos of predator_prey and fission_fusion using trained bots.

This script uses MeltingPot's pre-trained neural network policies to demonstrate
intelligent predator and prey behavior.
"""

import os
import sys
import cv2
import numpy as np
from typing import List

from meltingpot import substrate
from meltingpot import bot as meltingpot_bot
from meltingpot.configs.substrates import predator_prey__open, fission_fusion__open


class SimpleVideoRecorder:
    """Simplified video recorder."""

    def __init__(
        self,
        video_path: str,
        fps: int = 10,
        scale_factor: int = 4,
    ):
        """
        Initialize video recorder.

        Args:
            video_path: Path where video will be saved
            fps: Frames per second
            scale_factor: Factor to scale up the frame size
        """
        self.video_path = video_path
        self.fps = fps
        self.scale_factor = scale_factor
        self.writer = None
        self.frame_count = 0

    def add_frame(self, rgb_frame: np.ndarray):
        """Add a frame to the video."""
        # Ensure uint8
        if rgb_frame.dtype != np.uint8:
            rgb_frame = np.clip(rgb_frame, 0, 255).astype(np.uint8)

        # Scale up for visibility
        if self.scale_factor > 1:
            height, width = rgb_frame.shape[:2]
            new_height = height * self.scale_factor
            new_width = width * self.scale_factor
            rgb_frame = cv2.resize(
                rgb_frame,
                (new_width, new_height),
                interpolation=cv2.INTER_NEAREST  # Preserve pixel art
            )

        # Initialize writer on first frame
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

        # Convert RGB to BGR for OpenCV
        bgr_frame = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR)
        self.writer.write(bgr_frame)
        self.frame_count += 1

    def close(self):
        """Close the video writer."""
        if self.writer is not None:
            self.writer.release()
            print(f"Video saved: {self.video_path} ({self.frame_count} frames)")
        self.writer = None


def record_with_trained_bots(
    substrate_name: str,
    video_path: str,
    predator_bot_names: List[str],
    prey_bot_names: List[str],
    num_steps: int = 500,
    fps: int = 10,
    scale_factor: int = 4,
):
    """
    Record an episode using trained bots.

    Args:
        substrate_name: Name of the substrate (e.g., 'predator_prey__open')
        video_path: Where to save the video
        predator_bot_names: List of bot names for predators
        prey_bot_names: List of bot names for prey
        num_steps: Number of steps to run
        fps: Video frames per second
        scale_factor: How much to scale up the video
    """
    print("=" * 60)
    print(f"Recording {substrate_name} with Trained Bots")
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

    print(f"Players: {num_players} ({roles.count('predator')} predators, {roles.count('prey')} prey)")
    print(f"Max steps: {num_steps}")
    print()

    # Build environment
    print("Building environment...")
    env = substrate.build(substrate_name, roles=roles)
    print("✓ Environment created")

    # Create trained bot policies
    print("\nLoading trained bots...")
    policies = []
    predator_idx = 0
    prey_idx = 0

    for i, role in enumerate(roles):
        if role == 'predator':
            bot_name = predator_bot_names[predator_idx % len(predator_bot_names)]
            predator_idx += 1
        else:  # prey
            bot_name = prey_bot_names[prey_idx % len(prey_bot_names)]
            prey_idx += 1

        print(f"  Player {i} ({role}): {bot_name}")
        policy = meltingpot_bot.build(bot_name)
        policies.append(policy)

    print(f"✓ Loaded {len(policies)} trained bot policies")

    # Create video recorder
    print(f"\nInitializing video recorder...")
    recorder = SimpleVideoRecorder(video_path, fps=fps, scale_factor=scale_factor)

    try:
        # Reset environment
        print("\nStarting episode...")
        timestep = env.reset()

        # Initialize policy states
        policy_states = [policy.initial_state() for policy in policies]

        step_count = 0
        total_rewards = [0.0] * num_players

        # Run episode
        while not timestep.last() and step_count < num_steps:
            # Extract world RGB frame
            rgb_frame = None

            # Try to get WORLD.RGB observation
            if hasattr(timestep, 'observation') and len(timestep.observation) > 0:
                first_obs = timestep.observation[0]
                if 'WORLD.RGB' in first_obs:
                    rgb_frame = first_obs['WORLD.RGB']
                elif 'RGB' in first_obs:
                    # Fallback to agent's first-person view
                    rgb_frame = first_obs['RGB']

            # Record frame if available
            if rgb_frame is not None:
                recorder.add_frame(rgb_frame)

            # Get actions from trained policies
            actions = []
            for i, (policy, prev_state) in enumerate(zip(policies, policy_states)):
                # Policies expect the full multi-agent timestep
                action, policy_states[i] = policy.step(timestep, prev_state)
                actions.append(int(action))

            # Step environment
            timestep = env.step(actions)

            # Accumulate rewards
            for i, reward in enumerate(timestep.reward):
                total_rewards[i] += float(reward)

            step_count += 1

            # Progress indicator
            if step_count % 100 == 0:
                print(f"  Step {step_count}/{num_steps}...")

        print(f"\n✓ Episode completed ({step_count} steps)")

        # Print final stats
        print("\nFinal Statistics:")
        print(f"  Total steps: {step_count}")
        predator_count = roles.count('predator')
        print(f"  Predator rewards: {total_rewards[:predator_count]}")
        print(f"  Prey rewards: {total_rewards[predator_count:]}")
        print(f"  Total frames recorded: {recorder.frame_count}")

        return total_rewards

    finally:
        # Close recorder
        recorder.close()
        env.close()

    print("\n" + "=" * 60)
    print("Recording complete!")
    print("=" * 60)
    print(f"\nVideo saved to: {video_path}")


def main():
    """Main entry point."""
    # Configuration
    video_dir = "videos"
    os.makedirs(video_dir, exist_ok=True)

    # Trained bot names for predator_prey__open
    predator_bots = [
        'predator_prey__open__basic_predator_0',
        'predator_prey__open__basic_predator_1',
    ]

    prey_bots = [
        'predator_prey__open__smart_prey_0',
        'predator_prey__open__smart_prey_1',
        'predator_prey__open__smart_prey_2',
        'predator_prey__open__basic_prey_0',
        'predator_prey__open__basic_prey_1',
        'predator_prey__open__basic_prey_2',
    ]

    print("\n" + "=" * 60)
    print("MeltingPot Trained Bot Video Recording")
    print("=" * 60)
    print("\nThis script will record two videos:")
    print("1. Standard predator_prey with trained bots")
    print("2. Fission-fusion variant with trained bots")
    print()

    # Record standard predator_prey with trained bots
    print("\n### RECORDING 1: Standard Predator-Prey ###\n")
    predator_prey_rewards = record_with_trained_bots(
        substrate_name='predator_prey__open',
        video_path=os.path.join(video_dir, "predator_prey_trained.mp4"),
        predator_bot_names=predator_bots,
        prey_bot_names=prey_bots,
        num_steps=500,
        fps=10,
        scale_factor=4,
    )

    print("\n" + "=" * 60)
    input("\nPress Enter to continue to fission-fusion recording...")

    # Record fission_fusion with trained bots
    # Note: The bots were trained on predator_prey, so they won't know about
    # fission/fusion actions, but we can see how predators behave
    print("\n### RECORDING 2: Fission-Fusion Variant ###\n")
    print("NOTE: Bots were trained on standard predator_prey, so prey won't")
    print("use fission/fusion actions. Focus on predator targeting behavior.\n")

    fission_fusion_rewards = record_with_trained_bots(
        substrate_name='fission_fusion__open',
        video_path=os.path.join(video_dir, "fission_fusion_trained.mp4"),
        predator_bot_names=predator_bots,
        prey_bot_names=prey_bots,
        num_steps=500,
        fps=10,
        scale_factor=4,
    )

    # Summary comparison
    print("\n" + "=" * 60)
    print("COMPARISON SUMMARY")
    print("=" * 60)
    print(f"\nPredator-Prey (standard):")
    print(f"  Predator total rewards: {sum(predator_prey_rewards[:3]):.1f}")
    print(f"  Prey total rewards: {sum(predator_prey_rewards[3:]):.1f}")

    print(f"\nFission-Fusion (variant):")
    print(f"  Predator total rewards: {sum(fission_fusion_rewards[:3]):.1f}")
    print(f"  Prey total rewards: {sum(fission_fusion_rewards[3:]):.1f}")

    print("\nVideos saved:")
    print(f"  - {video_dir}/predator_prey_trained.mp4")
    print(f"  - {video_dir}/fission_fusion_trained.mp4")
    print("\nTo view:")
    print(f"  vlc {video_dir}/predator_prey_trained.mp4")
    print(f"  vlc {video_dir}/fission_fusion_trained.mp4")

    return 0


if __name__ == "__main__":
    sys.exit(main())
