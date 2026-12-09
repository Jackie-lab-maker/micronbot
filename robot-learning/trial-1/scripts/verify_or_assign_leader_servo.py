import os
from pathlib import Path
import subprocess
import sys

from scservo_sdk import COMM_RX_TIMEOUT, COMM_SUCCESS, PacketHandler, PortHandler
from scservo_sdk.protocol_packet_handler import INST_PING, PKT_ID, PKT_INSTRUCTION, PKT_LENGTH
from ports import arm_port

target = int(sys.argv[1])
if target not in range(1, 8):
    raise SystemExit("Leader servo target must be an ID from 1 to 7.")

path = arm_port("leader")
proto = PacketHandler(0)

def read_servo():
    port = PortHandler(path)
    found, malformed = [], []
    try:
        if not port.setBaudRate(1_000_000):
            raise SystemExit(f"Could not open leader port {path}")
        for motor_id in range(1, 254):
            request = [0] * 6
            request[PKT_ID] = motor_id
            request[PKT_LENGTH] = 2
            request[PKT_INSTRUCTION] = INST_PING
            _, result, _ = proto.txRxPacket(port, request)
            if result == COMM_SUCCESS:
                found.append(motor_id)
            elif result != COMM_RX_TIMEOUT:
                malformed.append(motor_id)
        if len(found) != 1 or malformed:
            raise SystemExit(f"Bus isolation could not be verified. Replies: {found}; malformed: {malformed}")
        motor_id = found[0]
        model, result, error = proto.ping(port, motor_id)
        if (model, result, error) != (777, COMM_SUCCESS, 0):
            raise SystemExit(f"Expected a healthy STS3215 at ID {motor_id}, got {(model, result, error)}")
        phase, result, error = proto.read1ByteTxRx(port, motor_id, 18)
        if (result, error) != (COMM_SUCCESS, 0):
            raise SystemExit(f"Could not read Phase on ID {motor_id}: {(result, error)}")
        return motor_id, phase
    finally:
        if port.is_open:
            port.closePort()

old_id, old_phase = read_servo()
print(f"Isolated STS3215 on {path}: ID {old_id}, Phase {old_phase}", flush=True)
if old_id != target:
    root = Path(os.environ.get("AM_ARM_LEROBOT_ROOT", Path.cwd()))
    utility = root / "examples/debug/motors.py"
    if not utility.is_file():
        raise SystemExit("Set AM_ARM_LEROBOT_ROOT to the LeRobot checkout before assigning an ID.")
    subprocess.run(
        [sys.executable, "-B", str(utility), "configure_motor_id", "--port", path, "--id", str(old_id), "--set_id", str(target)],
        check=False,
    )
    new_id, new_phase = read_servo()
    if new_id != target or new_phase != old_phase:
        raise SystemExit(f"Readback mismatch: ID {new_id}, Phase {new_phase}")
    print(f"Verified ID {old_id} -> {new_id}. Phase remains {new_phase}.", flush=True)
else:
    print(f"Verified existing ID {target}.", flush=True)
