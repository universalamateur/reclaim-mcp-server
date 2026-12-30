# Tool Reference

Each row shows the smallest profile that exposes that tool. `standard` includes `minimal`, and `full` includes both. All three profiles can modify calendar data.

The table covers this source tree. The [0.11.0 package](https://pypi.org/project/reclaim-mcp-server/0.11.0/) has 22 minimal, 39 standard and 49 full tools. Only the two Up Next actions below require a development checkout.

## Tool Profiles

Control which tools are exposed using `RECLAIM_TOOL_PROFILE`:

| Profile | Tools | Description |
|---------|-------|-------------|
| `minimal` | 22 | Core tasks + habits basics |
| `standard` | 41 | Core productivity (no niche tools) |
| `full` | 51 | All tools (default) |

---

## Tasks (19 tools)

| Tool | Profile | Description |
|------|---------|-------------|
| `list_tasks` | minimal | List active tasks (excludes completed by default) |
| `list_completed_tasks` | minimal | List completed and archived tasks |
| `get_task` | minimal | Get a single task by ID |
| `create_task` | minimal | Create new task for auto-scheduling |
| `update_task` | minimal | Update existing task properties |
| `mark_task_complete` | minimal | Mark task as complete |
| `delete_task` | minimal | Delete a task |
| `add_time_to_task` | standard | Log time spent on task (uses planner API) |
| `start_task` | standard | Start working on task (timer) |
| `stop_task` | standard | Stop working on task |
| `prioritize_task` | standard | Elevate task priority |
| `pin_task` | standard | Add a task to the Up Next queue (unreleased) |
| `unpin_task` | standard | Remove a task from the Up Next queue (unreleased) |
| `restart_task` | standard | Restart a completed task |
| `snooze_task` | standard | Defer scheduling for a preset duration |
| `clear_task_snooze` | standard | Make a snoozed task eligible for scheduling again |
| `unarchive_task` | standard | Return an archived task to active scheduling |
| `extend_task_duration` | standard | Increase planned time without logging work |
| `plan_work` | full | Schedule a work block for a task at a specific time |

---

## Schedule and availability (4 tools)

| Tool | Profile | Description |
|------|---------|-------------|
| `get_current_moment` | minimal | Check what is happening now |
| `get_next_moment` | minimal | Find the next scheduled activity |
| `get_working_hours` | standard | Read working hours and availability schemes |
| `find_available_times` | full | Suggest meeting slots for the requested attendees and duration |

---

## Calendar Events (5 tools)

| Tool | Profile | Description |
|------|---------|-------------|
| `list_events` | minimal | List calendar events within a time range |
| `list_personal_events` | minimal | List Reclaim-managed events (tasks, habits, focus) |
| `get_event` | minimal | Get single event by calendar ID and event ID |
| `set_event_rsvp` | full | Set RSVP status for event |
| `move_event` | full | Reschedule event to new time |

---

## Smart Habits (14 tools)

| Tool | Profile | Description |
|------|---------|-------------|
| `list_habits` | minimal | List all smart habits |
| `get_habit` | full | Get a single habit by lineage ID |
| `create_habit` | minimal | Create new smart habit for auto-scheduling |
| `update_habit` | minimal | Update habit properties |
| `delete_habit` | minimal | Delete a habit |
| `mark_habit_done` | minimal | Mark a habit instance as done |
| `skip_habit` | minimal | Skip a habit instance |
| `enable_habit` | standard | Enable a disabled habit |
| `disable_habit` | standard | Disable a habit without deleting |
| `lock_habit_instance` | full | Lock habit instance to prevent rescheduling |
| `unlock_habit_instance` | full | Unlock habit instance to allow rescheduling |
| `start_habit` | full | Start a habit session now |
| `stop_habit` | full | Stop a running habit session |
| `convert_event_to_habit` | full | Convert calendar event to habit |

---

## Analytics (2 tools)

| Tool | Profile | Description |
|------|---------|-------------|
| `get_user_analytics` | minimal | Personal productivity analytics (Pro plan) |
| `get_focus_insights` | standard | Focus time analysis and recommendations (Pro plan) |

**Available metrics**:
- `DURATION_BY_CATEGORY` - Time breakdown by category
- `DURATION_BY_DATE_BY_CATEGORY` - Daily time breakdown by category

---

## Focus Time (5 tools)

| Tool | Profile | Description |
|------|---------|-------------|
| `get_focus_settings` | minimal | Get current focus time settings |
| `update_focus_settings` | standard | Update focus duration and defense level |
| `lock_focus_block` | standard | Lock focus block to prevent rescheduling |
| `unlock_focus_block` | standard | Unlock focus block |
| `reschedule_focus_block` | standard | Move focus block to new time |

---

## Utility (2 tools)

| Tool | Profile | Description |
|------|---------|-------------|
| `health_check` | minimal | Server health check with version info |
| `verify_connection` | minimal | Verify API connection by fetching current user |
