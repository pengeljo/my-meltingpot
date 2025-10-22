#!/usr/bin/env python3
"""
Record a video of the fission_fusion environment with trained predators.

This script demonstrates the fission-fusion mechanics with trained predator bots
and random prey (since prey bots weren't trained for fission/fusion).
"""

import os
import sys
import cv2
import dm_env
import numpy as np
from typing import Optional

from meltingpot import substrate
from meltingpot import bot as meltingpot_bot
from meltingpot.configs.substrates import fission_fusion__open


class SimpleVideoRecorder:
    """Simplified video recorder for fission_fusion environment."""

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

        # Prey can use all 10 actions (including fission/fusion)
        # Predators only use 0-7 (no fission/fusion)
        if role == 'predator':
            self.max_action = 7  # No fission/fusion
        else:
            self.max_action = 9  # Can use fission/fusion

    def step(self, observation, info):
        """Select random action."""
        # Increase chance of movement actions (1-4) and occasionally use special actions
        if np.random.random() < 0.7:
            # Mostly movement
            action = np.random.randint(0, 8)
        else:
            # Sometimes special actions (for prey)
            action = np.random.randint(0, self.max_action + 1)

        return action, {}

    def reset(self):
        """Reset agent state."""
        pass


def record_episode(
    video_path: str,
    num_steps: int = 500,
    fps: int = 10,
    scale_factor: int = 4,
    use_trained_predators: bool = True,
):
    """
    Record an episode of fission_fusion with trained predators and random prey.

    Args:
        video_path: Where to save the video
        num_steps: Number of steps to run
        fps: Video frames per second
        scale_factor: How much to scale up the video
        use_trained_predators: If True, use trained neural network predators
    """
    print("=" * 60)
    print("Fission-Fusion Video Recording")
    print("=" * 60)

    # Get configuration
    config = fission_fusion__open.get_config()
    roles = config.default_player_roles
    num_players = len(roles)

    print(f"Players: {num_players} ({roles.count('predator')} predators, {roles.count('prey')} prey)")
    print(f"Max steps: {num_steps}")
    print(f"Action space: 10 actions (including FISSION and FUSION)")
    print(f"Predators: {'Trained neural networks' if use_trained_predators else 'Random'}")
    print()

    # Build environment
    print("Building environment...")
    env = substrate.build('fission_fusion__open', roles=roles)
    print("✓ Environment created")

    # Create agents - trained predators, random prey
    print("\nCreating agents...")
    agents = []
    policies = []

    # Bot names for trained predators
    predator_bot_names = [
        'predator_prey__open__basic_predator_0',
        'predator_prey__open__basic_predator_1',
    ]

    predator_idx = 0
    for i, role in enumerate(roles):
        if role == 'predator' and use_trained_predators:
            # Use trained predator bot
            bot_name = predator_bot_names[predator_idx % len(predator_bot_names)]
            print(f"  Player {i} (predator): {bot_name} [TRAINED]")
            policy = meltingpot_bot.build(bot_name)
            policies.append(policy)
            agents.append(None)  # Placeholder, will use policy
            predator_idx += 1
        else:
            # Use random agent for prey (and predators if not using trained)
            agent_type = "random prey" if role == 'prey' else "random predator"
            print(f"  Player {i} ({role}): {agent_type}")
            agent = RandomAgent(num_actions=10, role=role)
            agents.append(agent)
            policies.append(None)  # Placeholder, will use agent

    print(f"✓ Created {len(agents)} agents ({sum(1 for p in policies if p is not None)} trained bots)")

    # Create video recorder
    print(f"\nInitializing video recorder...")
    recorder = SimpleVideoRecorder(video_path, fps=fps, scale_factor=scale_factor)

    try:
        # Reset environment
        print("\nStarting episode...")
        timestep = env.reset()

        # Initialize policy states for trained bots
        policy_states = []
        for policy in policies:
            if policy is not None:
                policy_states.append(policy.initial_state())
            else:
                policy_states.append(None)

        # Reset random agents
        for agent in agents:
            if agent is not None:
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

            # Get actions from agents (mix of trained and random)
            actions = []
            for i in range(num_players):
                if policies[i] is not None:
                    # Use trained policy - create per-player timestep
                    player_timestep = dm_env.TimeStep(
                        step_type=timestep.step_type,
                        reward=timestep.reward[i] if timestep.reward else None,
                        discount=timestep.discount,
                        observation=timestep.observation[i]
                    )
                    action, policy_states[i] = policies[i].step(player_timestep, policy_states[i])
                    actions.append(int(action))
                else:
                    # Use random agent
                    obs = timestep.observation[i]
                    action, _ = agents[i].step(obs, {'step': step_count})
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

    video_path = os.path.join(video_dir, "fission_fusion_trained_predators.mp4")

    # Record episode with trained predators
    print("\nThis will record fission-fusion with TRAINED PREDATORS")
    print("(Prey will still be random since they weren't trained for fission/fusion)\n")

    record_episode(
        video_path=video_path,
        num_steps=500,  # 500 steps = ~50 seconds at 10 fps
        fps=10,
        scale_factor=4,  # Scale up 4x for better visibility
        use_trained_predators=True,  # Use trained neural network predators!
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
