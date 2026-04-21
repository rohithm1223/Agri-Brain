"""
Reinforcement Learning Module for Smart Farming
Implements a Q-learning agent that learns the optimal irrigation policy.

States: (soil_moisture_state, temperature_state)
  - soil_moisture_state : "Low" | "Medium" | "High"
  - temperature_state   : "Low" | "Optimal" | "High"

Actions:
  0 → "Water"
  1 → "Do Not Water"

Rewards:
  +1  if moisture transitions to Medium (optimal)
  -1  if moisture is already High and we Water (overwater)
  -1  if moisture stays Low (under-water / dryness)
   0  otherwise
"""

import numpy as np
import random

# ─── State / Action Definitions ───────────────────────────────────────────────

SOIL_STATES  = ["Low", "Medium", "High"]      # 0 1 2
TEMP_STATES  = ["Low", "Optimal", "High"]     # 0 1 2
ACTIONS      = [0, 1]                         # 0=Water, 1=DoNotWater
ACTION_NAMES = {0: "Water", 1: "Do Not Water"}

N_STATES  = len(SOIL_STATES) * len(TEMP_STATES)  # 9 state combinations
N_ACTIONS = len(ACTIONS)                          # 2


def encode_state(soil_idx: int, temp_idx: int) -> int:
    """Encode (soil_idx, temp_idx) pair into a single state index."""
    return soil_idx * len(TEMP_STATES) + temp_idx


def classify_soil(soil_moisture: int) -> tuple[str, int]:
    """Map raw soil moisture (0–1024) to a named state and its index."""
    if soil_moisture < 341:
        return "Low", 0
    elif soil_moisture < 682:
        return "Medium", 1
    else:
        return "High", 2


def classify_temp(temperature: float) -> tuple[str, int]:
    """Map temperature (°C) to a named state and its index."""
    if temperature < 15:
        return "Low", 0
    elif temperature <= 30:
        return "Optimal", 1
    else:
        return "High", 2


def compute_reward(action: int, soil_idx: int) -> float:
    """
    Reward function:
    - Water when Low  → +1 (good, prevents drought)
    - Water when High → -1 (bad, overwatering)
    - Do Not Water when Low  → -1 (bad, crop dries out)
    - Do Not Water when Medium/High → +0.5 (good, conserves water)
    """
    if action == 0:  # Water
        if soil_idx == 0:    # Low → reward
            return 1.0
        elif soil_idx == 1:  # Medium → slight negative (unnecessary)
            return -0.2
        else:                # High → penalise overwater
            return -1.0
    else:            # Do Not Water
        if soil_idx == 0:    # Low → penalise letting it dry
            return -1.0
        elif soil_idx == 1:  # Medium → good
            return 0.5
        else:                # High → good, avoids overwater
            return 0.5


class QLearningAgent:
    """
    Tabular Q-learning agent for irrigation control.

    Q-table shape: (N_STATES, N_ACTIONS)
    Update rule:   Q(s,a) ← Q(s,a) + α [r + γ·max_a'Q(s',a') − Q(s,a)]
    """

    def __init__(self, alpha: float = 0.1, gamma: float = 0.9, epsilon: float = 0.1):
        self.alpha   = alpha    # Learning rate
        self.gamma   = gamma    # Discount factor
        self.epsilon = epsilon  # Exploration rate (ε-greedy)

        # Initialise Q-table with small random values
        self.q_table = np.random.uniform(low=-0.01, high=0.01,
                                         size=(N_STATES, N_ACTIONS))
        self._trained = False

    # ── Training ──────────────────────────────────────────────────────────────

    def train(self, episodes: int = 3000):
        """
        Run Q-learning training simulation.
        Each episode samples a random state, picks an action (ε-greedy),
        receives a reward, then transitions to a next state.
        """
        for _ in range(episodes):
            # Random initial state
            soil_idx = random.randint(0, 2)
            temp_idx = random.randint(0, 2)
            state    = encode_state(soil_idx, temp_idx)

            for _ in range(10):  # steps per episode
                # ε-greedy action selection
                if random.random() < self.epsilon:
                    action = random.choice(ACTIONS)
                else:
                    action = int(np.argmax(self.q_table[state]))

                reward = compute_reward(action, soil_idx)

                # Simulate next soil state (simple transition)
                if action == 0:   # watered
                    next_soil_idx = min(soil_idx + 1, 2)
                else:              # not watered
                    next_soil_idx = max(soil_idx - 1, 0)

                # Temperature changes randomly
                next_temp_idx = random.randint(0, 2)
                next_state    = encode_state(next_soil_idx, next_temp_idx)

                # Q-update
                best_next = float(np.max(self.q_table[next_state]))
                self.q_table[state, action] += self.alpha * (
                    reward + self.gamma * best_next - self.q_table[state, action]
                )

                # Advance state
                soil_idx = next_soil_idx
                temp_idx = next_temp_idx
                state    = next_state

        self._trained = True
        print("[RL] Q-learning agent trained successfully.")

    # ── Inference ─────────────────────────────────────────────────────────────

    def decide(self, temperature: float, soil_moisture: int) -> dict:
        """
        Use the trained Q-table to select the optimal action for the
        current temperature and soil-moisture readings.
        Returns a dict with rl_decision and rl_q_values.
        """
        if not self._trained:
            self.train()

        soil_name, soil_idx = classify_soil(soil_moisture)
        temp_name, temp_idx = classify_temp(temperature)
        state = encode_state(soil_idx, temp_idx)

        best_action = int(np.argmax(self.q_table[state]))
        q_vals      = self.q_table[state].tolist()

        return {
            "rl_decision"  : ACTION_NAMES[best_action],
            "soil_state"   : soil_name,
            "temp_state"   : temp_name,
            "rl_q_values"  : {
                ACTION_NAMES[0]: round(q_vals[0], 4),
                ACTION_NAMES[1]: round(q_vals[1], 4),
            },
        }


# Singleton agent – trained once at import time
rl_agent = QLearningAgent(alpha=0.1, gamma=0.9, epsilon=0.1)
rl_agent.train()
