# 6. Quality of Service (QoS)

## The idea

Every publisher and subscriber has **QoS** settings that control delivery. The ones you'll meet most:

| Setting | Options | Meaning |
| --- | --- | --- |
| Reliability | `RELIABLE` / `BEST_EFFORT` | resend lost messages, or don't bother |
| History / depth | `KEEP_LAST n` | how many messages to queue (the `10` in `create_publisher(..., 10)`) |
| Durability | `VOLATILE` / `TRANSIENT_LOCAL` | whether late subscribers get the last message(s) |

**Compatibility rule:** a subscriber can't ask for more than the publisher offers.

| Publisher | Subscriber | Result |
| --- | --- | --- |
| RELIABLE | RELIABLE | ✓ |
| RELIABLE | BEST_EFFORT | ✓ (the subscriber just doesn't ask for resends) |
| BEST_EFFORT | BEST_EFFORT | ✓ |
| BEST_EFFORT | RELIABLE | ✗ **no data** |

That last row causes a classic puzzle:
- `ros2 topic hz` and `ros2 topic echo` show data. They adapt to the publisher: `hz` always subscribes best effort, and `echo` matches the publisher.
- But your node or RViz display receives nothing.
- The only clue is a warning in the subscriber's log: `New publisher discovered on topic ..., offering incompatible QoS. No messages will be received from it. Last incompatible policy: RELIABILITY`.

**Typical choices:**
- **Sensor streams** (scans, images, IMU) are often published BEST_EFFORT, the "sensor data" profile. A late scan is useless, and resending wastes Wi-Fi.
- **Commands and state** are RELIABLE.
- **Maps and robot descriptions** use TRANSIENT_LOCAL ("latched"), so RViz gets the map even if it starts after the map was published.

## Where it is in this repo

- Our driver uses the default (RELIABLE, depth 10) for everything.
- `rplidar_node` publishes `/scan` as RELIABLE here. We checked with `ros2 topic info -v /scan`.
- In `workstation/bringup.rviz`, the "Wheel Odometry" display subscribes RELIABLE, depth 10.
- On the workstation, a test subscriber used `qos_profile_sensor_data` (BEST_EFFORT). It still received the RELIABLE `/scan` (row 2 of the table).
- Later, `slam_toolbox` publishes `/map` as TRANSIENT_LOCAL, and RViz's map display must match that.

## Try it

```bash
ros2 topic info -v /scan             # shows "Reliability: RELIABLE" etc. for each endpoint
ros2 topic echo /scan --qos-reliability best_effort --once     # works (row 2)
```

Make the mismatch happen. Publish best effort, then subscribe reliable:

```bash
ros2 topic pub -r 2 /qos_test std_msgs/msg/String "{data: hi}" --qos-reliability best_effort
# second shell:
ros2 topic echo /qos_test --qos-reliability reliable     # nothing arrives
ros2 topic echo /qos_test --qos-reliability best_effort  # arrives
```

In RViz you can change a display's QoS in its "Topic" settings (Reliability Policy, Durability Policy). That's the first thing to check when a display says "no messages received".

## Check yourself

- RViz shows nothing on `/map`, but `ros2 topic hz /map` shows a slow rate. What would you check? (Durability and reliability on the RViz display, against `ros2 topic info -v /map`.)
