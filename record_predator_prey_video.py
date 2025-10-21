#!/usr/bin/env python3
"""
Record a video of the standard predator_prey environment with random agents.

This script records the original predator_prey game for comparison with
the fission_fusion variant.
"""

import os
import sys
import cv2
import numpy as np
from typing import Optional

from meltingpot import substrate
from meltingpot.configs.substrates import predator_prey__open


class SimpleVideoRecorder:
    """Simplified video recorder for predator_prey environment."""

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


class RandomAgent:
    """Simple random agent for demonstration."""

    def __init__(self, num_actions: int, role: str):
        """
        Initialize random agent.

        Args:
            num_actions: Number of possible actions
            role: 'predator' or 'prey'
        """
        self.num_actions = num_actions
        self.role = role

    def step(self, observation, info):
        """Select random action."""
        # Increase chance of movement actions (1-4) and occasionally use special actions
        if np.random.random() < 0.7:
            # Mostly movement
            action = np.random.randint(0, min(8, self.num_actions))
        else:
            # Sometimes special actions
            action = np.random.randint(0, self.num_actions)

        return action, {}

    def reset(self):
        """Reset agent state."""
        pass


def record_episode(
    video_path: str,
    num_steps: int = 500,
    fps: int = 10,
    scale_factor: int = 4,
):
    """
    Record an episode of predator_prey with random agents.

    Args:
        video_path: Where to save the video
        num_steps: Number of steps to run
        fps: Video frames per second
        scale_factor: How much to scale up the video
    """
    print("=" * 60)
    print("Predator-Prey Video Recording (Standard)")
    print("=" * 60)

    # Get configuration
    config = predator_prey__open.get_config()
    roles = config.default_player_roles
    num_players = len(roles)

    print(f"Players: {num_players} ({roles.count('predator')} predators, {roles.count('prey')} prey)")
    print(f"Max steps: {num_steps}")
    print(f"Action space: 8 actions (standard predator_prey)")
    print()

    # Build environment
    print("Building environment...")
    env = substrate.build('predator_prey__open', roles=roles)
    print("✓ Environment created")

    # Create random agents
    print("\nCreating random agents...")
    agents = []
    for i, role in enumerate(roles):
        agent = RandomAgent(num_actions=8, role=role)
        agents.append(agent)
    print(f"✓ Created {len(agents)} random agents")

    # Create video recorder
    print(f"\nInitializing video recorder...")
    recorder = SimpleVideoRecorder(video_path, fps=fps, scale_factor=scale_factor)

    try:
        # Reset environment
        print("\nStarting episode...")
        timestep = env.reset()

        # Reset agents
        for agent in agents:
            agent.reset()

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
            else:
                print(f"Warning: No RGB frame at step {step_count}")

            # Get actions from agents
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

            # Progress indicator
            if step_count % 100 == 0:
                print(f"  Step {step_count}/{num_steps}...")

        print(f"\n✓ Episode completed ({step_count} steps)")

        # Print final stats
        print("\nFinal Statistics:")
        print(f"  Total steps: {step_count}")
        print(f"  Predator rewards: {total_rewards[:3]}")
        print(f"  Prey rewards: {total_rewards[3:]}")
        print(f"  Total frames recorded: {recorder.frame_count}")

    finally:
        # Close recorder
        recorder.close()
        env.close()

    print("\n" + "=" * 60)
    print("Recording complete!")
    print("=" * 60)
    print(f"\nVideo saved to: {video_path}")
    print(f"\nTo play the video:")
    print(f"  vlc {video_path}")
    print(f"  or")
    print(f"  ffplay {video_path}")


def main():
    """Main entry point."""
    # Configuration
    video_dir = "videos"
    os.makedirs(video_dir, exist_ok=True)

    video_path = os.path.join(video_dir, "predator_prey_demo.mp4")

    # Record episode
    record_episode(
        video_path=video_path,
        num_steps=500,  # 500 steps = ~50 seconds at 10 fps
        fps=10,
        scale_factor=4,  # Scale up 4x for better visibility
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
