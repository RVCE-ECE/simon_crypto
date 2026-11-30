# cocotb test for tt_um_hybrid_crypto_sel (use with the TT template's test/tb.v + Makefile)
import os
import random
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge, Timer

async def wr(dut, addr, data, uio_hi):
    dut.ui_in.value = data
    dut.uio_in.value = uio_hi | 0x10 | addr
    await ClockCycles(dut.clk, 1)
    dut.uio_in.value = uio_hi | addr

async def rd(dut, addr, uio_hi):
    dut.uio_in.value = uio_hi | addr
    # 15 ns (< 20 ns clock period): enough for combinational settling in the
    # gate-level netlist (1 ns unit delay per cell) as well as in RTL.
    await Timer(15, unit="ns")
    return int(dut.uo_out.value)

async def run(dut, uio_hi):
    dut.uio_in.value = uio_hi | 0x20
    await ClockCycles(dut.clk, 1)
    dut.uio_in.value = uio_hi
    for _ in range(200):
        await ClockCycles(dut.clk, 1)
        if int(dut.uio_out.value) & 0x80:
            return
    assert False, "timeout waiting for DONE"

@cocotb.test()
async def test_simon_kat(dut):
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 1)

    key, pt = 0x1918111009080100, 0x65656877      # SIMON-32/64 paper test vector
    hi = 0x40                                       # FORCE_SIMON
    for i in range(8):
        await wr(dut, 4 + i, (key >> (8 * i)) & 0xFF, hi)
    for i in range(4):
        await wr(dut, i, (pt >> (8 * i)) & 0xFF, hi)
    await run(dut, hi)
    ct = 0
    for i in range(4):
        ct |= (await rd(dut, i, hi)) << (8 * i)
    dut._log.info(f"ct = {ct:08x}")
    assert ct == 0xC69BE9BB

@cocotb.test()
async def test_selection_control_pkt(dut):
    # TCP + port 502 -> control -> high_sec -> AES expected -> AES_REQ flag
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    dut.ena.value = 1
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 1)
    await wr(dut, 12, 0b0000_1010, 0)   # protocol=TCP, dst_port_502=1, length=len_high
    await wr(dut, 13, 0b0_1000_1, 0)    # hw_sup=1, power_mode=hp (2)
    st = await rd(dut, 12, 0)
    assert st & 0x3 == 0, f"expected crypt_sel=AES, status={st:02x}"
    await run(dut, 0)
    st = await rd(dut, 12, 0)
    assert st & 0x10, f"expected AES_REQ set, status={st:02x}"


# ---------------------------------------------------------------------------
# Additional tests (added during Tiny Tapeout integration)
# ---------------------------------------------------------------------------
def ref_security(pac, plen, freq, anam, trust):
    """Independent Python model of security_logic (0=low 1=mid 2=high 3=error)."""
    # pac: 0=control 1=sensor 2=bulk ; plen/freq/anam: 0,1,2
    if pac == 2:  # bulk
        if freq == 1:
            if plen == 2: return 0
            if plen == 1: return 1
            return 0
        if freq == 2:
            if trust == 1:
                return 2 if anam == 2 else 0
            return 2
        return 0
    if pac == 1:  # sensor
        if anam == 2: return 2
        if anam == 0: return 1
        if freq in (0, 1): return 1
        if plen == 0: return 0
        if plen == 1: return 1
        return 0
    if pac == 0:  # control
        return 2
    return 3


def ref_crypt_sel(cfg0, cfg1):
    protocol = cfg0 & 1
    port502 = (cfg0 >> 1) & 1
    length = (cfg0 >> 2) & 3
    pac_rate = (cfg0 >> 4) & 3
    trust = (cfg0 >> 6) & 1
    lat = (cfg0 >> 7) & 1
    hw = cfg1 & 1
    anam = (cfg1 >> 1) & 3
    pm = (cfg1 >> 3) & 3
    pac = 0 if (protocol == 0 and port502) else (1 if protocol == 1 else 2)
    plen = length if length < 3 else 0
    freq = pac_rate if pac_rate < 3 else 0
    an = anam if anam < 3 else 0
    sec = ref_security(pac, plen, freq, an, trust)
    hs = int(sec == 2)
    aes = 3 * hs + 2 * (plen == 2) + 2 * hw - 2 * (pm == 0) - 1 * lat
    sim = (3 * (pm == 0) + 2 * (hw == 0) + 2 * lat + (plen == 0) + (plen == 1)
           - 2 * hs - (plen == 2))
    return 0 if aes > sim else (1 if aes < sim else 3)


async def reset(dut):
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 1)


@cocotb.test()
async def test_selection_sweep(dut):
    """All 256 x 32 CFG0/CFG1 values (sampled in gate-level mode): crypt_sel must match the Python model."""
    await reset(dut)
    if os.environ.get("GATES") == "yes":
        # gate-level sim is much slower: sample 512 random points instead of all 8192
        rng = random.Random(1234)
        points = [(rng.randrange(256), rng.randrange(32)) for _ in range(512)]
    else:
        points = [(c0, c1) for c1 in range(32) for c0 in range(256)]
    mism = 0
    for cfg0, cfg1 in points:
        await wr(dut, 13, cfg1, 0)
        await wr(dut, 12, cfg0, 0)
        got = (await rd(dut, 12, 0)) & 0x3
        exp = ref_crypt_sel(cfg0, cfg1)
        if got != exp:
            mism += 1
            dut._log.error(f"cfg0={cfg0:02x} cfg1={cfg1:02x} got={got} exp={exp}")
    assert mism == 0, f"{mism} selection mismatches"


@cocotb.test()
async def test_selector_picks_simon(dut):
    """Low-power, no HW AES support, UDP sensor, short packet -> SIMON runs on-chip (no FORCE)."""
    await reset(dut)
    key, pt = 0x1918111009080100, 0x65656877
    for i in range(8):
        await wr(dut, 4 + i, (key >> (8 * i)) & 0xFF, 0)
    for i in range(4):
        await wr(dut, i, (pt >> (8 * i)) & 0xFF, 0)
    # protocol=UDP(1), length=len_low, pac_rate=low, trust=1, latency_req=1
    await wr(dut, 12, 0b1100_0001, 0)
    await wr(dut, 13, 0b00000, 0)       # hw_sup=0, anamoly=0, power_mode=lp
    st = await rd(dut, 12, 0)
    assert st & 0x3 == 1, f"expected crypt_sel=SIMON, status={st:02x}"
    await run(dut, 0)
    st = await rd(dut, 12, 0)
    assert st & 0x08, f"DONE not set, status={st:02x}"
    assert not st & 0x10, f"AES_REQ must be clear, status={st:02x}"
    ct = 0
    for i in range(4):
        ct |= (await rd(dut, i, 0)) << (8 * i)
    assert ct == 0xC69BE9BB, f"ct={ct:08x}"
    # key is write-only
    for a in range(4, 12):
        assert (await rd(dut, a, 0)) == 0


@cocotb.test()
async def test_tie_sets_error(dut):
    """crypt_sel == 'error' (tie) -> ERR flag, no SIMON run, no AES_REQ."""
    await reset(dut)
    tie = None
    for c1 in range(32):
        for c0 in range(256):
            if ref_crypt_sel(c0, c1) == 3:
                tie = (c0, c1)
                break
        if tie:
            break
    assert tie is not None
    await wr(dut, 12, tie[0], 0)
    await wr(dut, 13, tie[1], 0)
    await run(dut, 0)
    st = await rd(dut, 12, 0)
    assert st & 0x20, f"ERR not set, status={st:02x}"
    assert not st & 0x10 and not st & 0x04, f"unexpected status={st:02x}"
