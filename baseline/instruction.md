# Run UI Design RL Episode

Run one episode of the UI design reinforcement learning environment.

## Steps

1. Run the episode script with the pinned prompt:
   ```
   bash /scripts/run_episode.sh
   ```

2. The script will run 3 iterations automatically:
   - Generate HTML → take screenshot → evaluate → critique → repeat

3. When complete, report the reward:
   ```
   cat /logs/verifier/reward.txt
   ```

## Important

- Do NOT modify any scripts or files
- Do NOT write code - just run the episode
- If the episode script fails, check `/logs/verifier/` for partial output
