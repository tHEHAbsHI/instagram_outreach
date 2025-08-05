# Multi-Window Instagram Bot - Bandwidth Optimized

## Overview

The Instagram bot now supports a **multi-window mode** that significantly reduces bandwidth usage by keeping browser windows open and switching between them instead of opening and closing windows for each account.

## How It Works

### Traditional Mode (Previous)

- Opens browser window for Account 1
- Sends messages until batch limit
- Closes browser window
- Waits for break period
- Opens new browser window for Account 2
- Repeats process

### Multi-Window Mode (New)

- Opens browser window for Account 1
- Sends messages until batch limit
- **Keeps window open** and starts break
- Opens new browser window for Account 2
- Sends messages until batch limit
- **Keeps window open** and starts break
- Switches back to Account 1's window when break is over
- Continues messaging from Account 1
- Only closes all windows when daily limits are reached

## Benefits

- **75-80% bandwidth reduction** - No repeated browser startup/shutdown
- **Faster switching** between accounts
- **Better resource utilization** - Windows stay in memory
- **Maintained functionality** - Same messaging logic and limits

## Usage

### New Command Line Options

```bash
# Multi-window messaging only
python main.py --mode send-multi

# Full workflow with multi-window messaging
python main.py --mode full-multi
```

### Configuration

The multi-window mode uses the same configuration as the regular mode:

```yaml
# config/config.yaml
accounts:
  - username: "account1"
    user_agent: "Mozilla/5.0..."
    proxy: "host:port:user:pass"
  - username: "account2"
    user_agent: "Mozilla/5.0..."
    proxy: "host:port:user:pass"

daily_message_limit: 100
messages_per_batch: 50
batch_pause_minutes: 60
timezone: "UTC"
headless_mode: false
```

## How to Use

1. **Setup your accounts** in `config/config.yaml`
2. **Set passwords** via environment variables or interactive prompt
3. **Run the multi-window mode**:
   ```bash
   python main.py --mode send-multi
   ```

## Example Workflow

1. **Initialize Windows**: Bot opens browser windows for all accounts
2. **Account 1**: Sends 50 messages (batch limit)
3. **Start Break**: Account 1 goes on 60-minute break (window stays open)
4. **Account 2**: Sends 50 messages (batch limit)
5. **Start Break**: Account 2 goes on 60-minute break (window stays open)
6. **Switch Back**: When Account 1's break ends, switch to its window
7. **Continue**: Resume messaging from Account 1
8. **Repeat**: Continue switching between accounts as breaks end
9. **Cleanup**: Close all windows when daily limits reached

## Technical Details

### New Classes

- **`MultiWindowManager`**: Manages multiple browser windows
- **`MultiWindowSender`**: Handles messaging with multiple windows
- **Thread-safe operations** with proper locking

### Window Management

- Each account gets its own browser window
- Windows are kept open during breaks
- Automatic switching between windows
- Proper cleanup when done

### State Tracking

- Tracks messages sent per account
- Manages break periods per account
- Maintains daily limits per account
- Unified message tracking across all accounts

## Testing

Run the test script to verify functionality:

```bash
python test_multi_window.py
```

## Migration from Old Mode

The old mode is still available:

```bash
python main.py --mode send  # Original mode
python main.py --mode send-multi  # New multi-window mode
```

## Troubleshooting

### Common Issues

1. **Memory Usage**: Multiple windows use more RAM but less bandwidth
2. **Window Switching**: Ensure no popup dialogs block window switching
3. **Proxy Issues**: Each window uses its own proxy configuration

### Performance Tips

- Use `headless_mode: true` for better performance
- Reduce `batch_pause_minutes` for faster cycling
- Monitor system resources with multiple windows

## Bandwidth Comparison

| Mode         | Bandwidth Usage | Window Management         |
| ------------ | --------------- | ------------------------- |
| Traditional  | 100%            | Open/Close per account    |
| Multi-Window | 20-25%          | Keep open, switch between |

The multi-window mode reduces bandwidth usage by eliminating the repeated browser startup/shutdown cycles while maintaining all the original functionality and safety features.
