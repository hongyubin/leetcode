import datetime
import lldb
import time

LOG_PATH = "/tmp/bob-ctf-audit/lldb-trace.log"

EVENTS = {
    0x100064628: "refreshState.entry",
    0x100064c08: "fetchByReceipt.entry",
    0x100064ed8: "InAppReceipt.validate.call",
    0x1000651e0: "receipt.validate.accepted",
    0x10006520c: "receipt.purchases.return",
    0x1000649b0: "newInfo.ready",
    0x1000649bc: "state.pro.branch",
    0x100064aa8: "state.freeTrial.branch",
    0x100064abc: "state.freeTrial.active",
    0x100064b68: "state.freeTrial.expired",
    0x100065710: "purchase.pro.valid",
    0x100065824: "purchase.freeTrial.matched",
}


def _log(message):
    line = f"{datetime.datetime.now().isoformat(timespec='milliseconds')} {message}"
    print(line, flush=True)
    with open(LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _reg(frame, name):
    value = frame.FindRegister(name)
    if not value.IsValid():
        return None
    return value.GetValueAsUnsigned()


def _read(process, address, size):
    if not address:
        return None
    error = lldb.SBError()
    data = process.ReadMemory(address, size, error)
    if not error.Success():
        return None
    return data


def _number_from_data(data, offset, size, signed=False):
    if data is None or len(data) < offset + size:
        return None
    return int.from_bytes(data[offset:offset + size], "little", signed=signed)


def _info_summary(process, pointer):
    data = _read(process, pointer, 0x28) if pointer else None
    if data is None:
        return "info=<invalid>"
    had_pro = _number_from_data(data, 0x10, 1)
    had_trial = _number_from_data(data, 0x11, 1)
    date_bits = _number_from_data(data, 0x18, 8)
    return f"info={pointer:#x} hadBuyPro={had_pro} hadBuyFreeTrial={had_trial} dateBits={date_bits:#x}"


def on_breakpoint(frame, bp_loc, internal_dict):
    target = frame.GetThread().GetProcess().GetTarget()
    address = bp_loc.GetAddress().GetFileAddress()
    event = EVENTS.get(address, f"unknown:{address:#x}")
    process = frame.GetThread().GetProcess()
    pc = frame.GetPC()
    x0 = _reg(frame, "x0")
    x1 = _reg(frame, "x1")
    x20 = _reg(frame, "x20")
    x21 = _reg(frame, "x21")
    details = []

    if event == "receipt.purchases.return":
        count_data = _read(process, x0, 0x18)
        count = _number_from_data(count_data, 0x10, 8) if count_data else None
        details.append(f"purchasesArray={x0:#x} count={count}")

    if event in {"newInfo.ready", "state.freeTrial.branch", "state.freeTrial.active", "state.freeTrial.expired"}:
        details.append(_info_summary(process, x20))

    if event in {"state.pro.branch", "state.freeTrial.branch"}:
        manager_data = _read(process, x21, 0x38)
        state = _number_from_data(manager_data, 0x30, 1) if manager_data else None
        details.append(f"manager={x21:#x} stateBefore={state}")

    _log(
        f"EVENT {event} pc={pc:#x} x0={x0:#x} x1={x1:#x} x20={x20:#x} x21={x21:#x}"
        + (f" | {' '.join(details)}" if details else "")
    )
    return False


def install(debugger, command, result, internal_dict):
    target = debugger.GetSelectedTarget()
    if not target.IsValid():
        raise RuntimeError("No valid LLDB target selected")
    open(LOG_PATH, "w").close()
    debugger.HandleCommand("breakpoint delete --force")
    for index, (address, name) in enumerate(EVENTS.items(), start=1):
        debugger.HandleCommand(f"breakpoint set --shlib Bob --address {address:#x}")
        debugger.HandleCommand(f"breakpoint command add --python-function bob_lldb_trace.on_breakpoint {index}")
        _log(f"INSTALLED {name} fileAddress={address:#x} breakpoint={index}")


def run(debugger, command, result, internal_dict):
    target = debugger.GetSelectedTarget()
    process = target.GetProcess()
    if process.IsValid():
        process.Kill()

    debugger.HandleCommand("settings set target.process.async-mode true")
    debugger.HandleCommand("process launch --no-stdio")
    process = target.GetProcess()
    if not process.IsValid():
        raise RuntimeError("Launch failed: process is invalid")

    _log(f"PROCESS launched pid={process.GetProcessID()}")
    deadline = time.time() + 25.0
    while time.time() < deadline:
        state = process.GetState()
        if state == lldb.eStateExited:
            _log(f"PROCESS exited before deadline exit={process.GetExitStatus()}")
            return
        time.sleep(0.5)

    _log(f"PROCESS stopping state={process.GetState()}")
    process.Stop()
    time.sleep(1.0)
    _log(f"PROCESS killing state={process.GetState()}")
    process.Kill()
    _log("PROCESS killed runtime trace complete")
