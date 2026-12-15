"""N-Channel JFET transfer characteristic: ID = IDSS * (1 - VGS/VP)^2."""
import numpy as np
import matplotlib.pyplot as plt


def validate(idss_ma, vp_v):
    """Input: IDSS [mA], VP [V]. Output: None. Raises ValueError if unphysical."""
    if idss_ma <= 0:
        raise ValueError(f"IDSS must be > 0 mA (got {idss_ma})")
    if vp_v >= 0:
        raise ValueError(f"VP must be < 0 V for N-channel (got {vp_v})")


def drain_current(idss_ma, vp_v, vgs_v):
    """Input: IDSS [mA], VP [V], VGS [V]. Output: ID [mA] (0 in cutoff)."""
    if vgs_v > 0:
        raise ValueError(f"VGS must be <= 0 V (got {vgs_v})")
    if vgs_v <= vp_v:                      # cutoff: AC-02
        return 0.0
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2


def transfer_curve(idss_ma, vp_v, n=101):
    """Input: IDSS [mA], VP [V], number of points. Output: (VGS [V][], ID [mA][])."""
    vgs = np.linspace(vp_v, 0.0, n)        # valid range only
    id_ma = np.array([drain_current(idss_ma, vp_v, v) for v in vgs])
    return vgs, id_ma


def plot_transfer(vgs, id_ma, idss_ma, vp_v, out_png="jfet_transfer.png"):
    """Input: curve arrays + params + filename. Output: path of saved PNG."""
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(vgs, id_ma, "b-", lw=2)
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.set_title(f"N-Channel JFET Transfer Curve  IDSS={idss_ma} mA, VP={vp_v} V")
    ax.grid(True, alpha=0.3)
    ax.set_xlim(vp_v, 0.0)
    ax.set_ylim(0.0, idss_ma * 1.05)
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    return out_png


if __name__ == "__main__":
    IDSS, VP = 8.0, -4.0
    validate(IDSS, VP)
    vgs, id_ma = transfer_curve(IDSS, VP)
    print(f"IDSS = {IDSS} mA, VP = {VP} V")
    for v, i in zip(vgs[::10], id_ma[::10]):
        print(f"VGS = {v:6.2f} V  ->  ID = {i:6.3f} mA")
    print("saved:", plot_transfer(vgs, id_ma, IDSS, VP))
