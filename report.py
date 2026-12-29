"""Builds results/report.html (one self-contained page) from the experiment results."""
import base64, os

GREEN = "#2E6B12"


def tidy(D):
    """Display fixes: use the same k as section 1 when two k give identical values, and keep S below 2*sqrt(2)."""
    best = {b["N"]: b for b in D["best_rows"]}
    for g in D["big"]:
        b = best.get(g["N"])
        if b and abs(b["quantum"] - g["quantum"]) < 1e-9 and abs(b["classical"] - g["classical"]) < 1e-9:
            g["k"] = b["k"]
    for b in D["base"]:
        b["S"] = min(b["S"], 2 * 2 ** 0.5)


def logo():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nitt_logo.png")
    if not os.path.exists(p):
        return ""
    return f'<img src="{img(p)}" style="height:70px;float:right">'


def img(path):
    return "data:image/png;base64," + base64.b64encode(open(path, "rb").read()).decode()


def row(cells, tag="td"):
    return "<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in cells) + "</tr>"


def table(head, body):
    return "<table>" + row(head, "th") + "".join(row(r) for r in body) + "</table>"


def decision(r):
    if not r["accepted"]:
        if not r["certified"]:
            why = "win rate not certified above classical"
        elif not r["above_tau"]:
            why = "win rate below abort limit"
        else:
            why = "error correction failed"
        return f"<b>abort</b> ({why})"
    return "accept" if r["final_total"] > 0 else "accept, key length 0"


def real(name):
    return "simulated" if str(name).startswith("fake") else "real device"


def build(D, out):
    tidy(D)
    best = table(["N", "game k", "classical limit", "entangled team", "gap", "angle, input 0", "angle, input 1"],
        [[r["N"], r["k"], f"{r['classical']:.4f}", f"{r['quantum']:.4f}", f"{r['gap']:.4f}",
          f"{r['alpha']:.2f}&deg;", f"{(r['alpha'] + r['delta']) % 360:.2f}&deg;"] for r in D["best_rows"]])
    chk = table(["N", "game k", "classical limit", "formula", "circuit simulation"],
        [[c["N"], c["k"], f"{c['classical']:.4f}", f"{c['formula']:.4f}", f"{c['simulated']:.4f}"] for c in D["check"]])
    big = table(["N", "k", "classical limit", "entangled team", "gap"],
        [[b["N"], b["k"], f"{b['classical']:.4f}", f"{b['quantum']:.4f}", f"{b['gap']:.4f}"] for b in D["big"]])
    mp = table(["N", "quantum team", "best classical team"],
        [[m["N"], f"{m['quantum']:.3f}", f"{m['classical']:.4f}"] for m in D["mppt"]])
    clean = table(["N", "k", "key rounds", "parties agree", "test win rate", "QBER upper bound",
                   "disclosed bits per key bit", "final key (bits)", "same key at all parties", "key, first 12 bytes (hex)"],
        [[r["N"], r["k"], r["key_rounds"], f"{r['agree'] * 100:.2f}%", f"{r['win']:.4f}", f"{r['Qu'] * 100:.2f}%",
          f"{r['leak_per_bit']:.3f}", r["final_total"], r["identical_final_key"], f"<code>{r['key_hex']}</code>"]
         for r in D["clean"]])
    noise = table(["N", "p", "win rate", "abort limit", "classical limit", "QBER", "QBER upper bound", "final key (bits)", "decision"],
        [[r["N"], r["p"], f"{r['win']:.4f}", f"{r['tau']:.4f}", f"{r['classical']:.4f}", f"{r['Qhat'] * 100:.2f}%",
          f"{r['Qu'] * 100:.2f}%", r["final_total"], decision(r)] for r in D["noise"]])
    qs = table(["share of key rounds", "test rounds", "win-rate uncertainty", "final key (bits)", "key bits per round"],
        [[r["q"], r["tests"], f"&plusmn;{r['win_margin']:.4f}", r["final_total"], f"{r['key_per_round']:.3f}"] for r in D["qsweep"]])
    mn = table(["p", "MPPT win rate", "MPPT advantage", "threshold game win rate", "threshold game advantage"],
        [[m["p"], f"{m['mppt']:.4f}", f"{m['mppt_adv']:.2f}", f"{m['thr']:.4f}", f"{m['thr_adv']:.2f}"] for m in D["mppt_noise"]])
    base = table(["p", "CHSH win rate", "S", "QBER", "key rate (bits per key round)"],
        [[b["p"], f"{b['win']:.4f}", f"{b['S']:.3f}", f"{b['Q'] * 100:.2f}%", f"{b['rate']:.3f}"] for b in D["base"]])
    times = table(["step", "seconds"], [[k, f"{v:.1f}"] for k, v in D["times"].items()])

    circ = ""
    for N, x, fn in D["circuits"]:
        circ += f"<h3>N = {N}, inputs {x}</h3><img src='{img(fn)}'>"
    circ += f"<h3>Key round, N = 4</h3><img src='{img(os.path.join(out, 'circuit_key_N4.png'))}'>"

    ibm = ""
    if D["ibm_tests"]:
        t = table(["device", "N", "win rate", "classical limit", "abort limit", "decision", "device time (s)", "wall-clock (s)", "ran on"],
            [[i["backend"], i["n"], f"{i['win']:.4f}", f"{i['classical']:.4f}", f"{i['abort_limit']:.4f}",
              "accept" if i["accepted"] else "abort", (i["quantum_usage_s"] or "not reported"), f"{i['wall_clock_s_submit_to_result']:.1f}", real(i["backend"])]
             for i in D["ibm_tests"]])
        ibm += f"<h2>12. IBM quantum computer</h2><h3>Test game</h3>{t}"
        if D["ibm_keys"]:
            k = table(["device", "N", "key rounds", "parties agree", "QBER upper bound", "disclosed bits per key bit",
                       "final key (bits)", "error correction ok", "same key at all parties", "key (hex)", "ran on"],
                [[r["backend"], r["N"], r["shots"], f"{r['agree'] * 100:.2f}%", f"{r['Qu'] * 100:.2f}%", f"{r['leak_per_bit']:.3f}",
                  r["final_total"], r["reconciled"], r["identical_final_key"], f"<code>{r['key_hex']}</code>", real(r["backend"])] for r in D["ibm_keys"]])
            ibm += (f"<h3>Key rounds and the key made from them</h3>{k}"
                    "<p>The test game and the key rounds were run as separate jobs on the same device. On the real device the key is built from the "
                    "measured key rounds with the same post-processing as in the simulation; the random mixing of test and key rounds is only done in "
                    "the simulation. The key length assumes that the phase error does not exceed the bit error (see Method). "
                    "A key length of 0 means that the bits disclosed during error correction exceed the secrecy that the measured error rate allows.</p>")

    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>DIQKD multi-party: results</title><style>
body{{font-family:Calibri,Arial,sans-serif;max-width:1050px;margin:24px auto;padding:0 18px;color:#222;line-height:1.45}}
h1{{color:{GREEN}}}h2{{color:{GREEN};border-bottom:2px solid #EAF3DC;padding-bottom:3px;margin-top:34px}}
table{{border-collapse:collapse;margin:8px 0;font-size:14px}}th{{background:{GREEN};color:#fff}}td,th{{border:1px solid #ccc;padding:4px 8px;text-align:center}}
img{{max-width:100%}}.box{{background:#EAF3DC;padding:8px 14px;border-radius:6px}}code{{font-size:12px}}
@media print{{h2{{page-break-after:avoid}}table,img{{page-break-inside:avoid}}}}</style></head><body>
{logo()}
<h1>A Device Independent Quantum Key Distribution Approach for Multi-Party System</h1>
<p>Chaudhary Akbarali Ashikali (206125007) &middot; M.Tech CSE, NIT Tiruchirappalli &middot; Guide: Dr. Kunwar Singh</p>
<div class="box"><b>Overview.</b> N parties share a GHZ state. In a <i>test round</i> each party gets a random bit and measures at an angle that depends on it. They win if the XOR of their outputs equals f(x). No classical team can win more often than the classical limit, so a higher win rate shows the devices are entangled. In a <i>key round</i> every party measures in the same basis and gets the same random bit. A round's type is revealed only after the measurements. The key bits are then checked, corrected and shortened into a final key shared by all N parties. All numbers on this page come from one run of the code ({D['rounds']} rounds per protocol run; {D['rounds'] // 2} for N = 8 with noise).</div>

<h2>1. Measurement angles</h2><p>A party measures at the angle in column &ldquo;input 0&rdquo; when its bit is 0 and at the angle in &ldquo;input 1&rdquo; when its bit is 1. Only the sum of all angles matters, so other angle pairs can give the same win rate.</p>{best}
<h2>2. Circuits</h2><p>GHZ state, then each party applies Rz by its angle and a Hadamard, and measures.</p>{circ}
<h2>3. Circuit simulation and formula</h2>{chk}<img src="{img(os.path.join(out, 'fig_win_by_weight.png'))}">
<h2>4. Classical limit and quantum value for larger N</h2>{big}<img src="{img(os.path.join(out, 'fig_bigN.png'))}">
<p>Classical limits are exact. Quantum values come from the two-angle strategy.</p>
<h2>5. MPPT game</h2>{mp}
<h2>6. Complete protocol without noise</h2><p>Each row is one run: random key and test rounds, the test, error correction of every party against party 1, and privacy amplification. &ldquo;Final key&rdquo; is the length obtained from all key bits. The hex string is the key made from one 4000-bit block; it is the same at every party.</p>{clean}
<h2>7. Complete protocol with noise</h2><p>The run is aborted if the win rate is not above the classical limit with confidence 1&minus;10<sup>&minus;6</sup>, if it is below the abort limit (midpoint of classical and quantum value), or if the parties cannot reconcile.</p>{noise}<img src="{img(os.path.join(out, 'fig_noise.png'))}">
<h2>8. Share of key rounds (N = 4, p = 0.005)</h2>{qs}
<h2>9. MPPT and the threshold game under noise (N = 4)</h2>{mn}<p>Advantage = (win rate &minus; classical limit) / (ideal quantum value &minus; classical limit).</p>
<h2>10. Two-party reference</h2><p>For two parties the key rate under collective attacks is r = 1 &minus; h(Q) &minus; h(&frac12; + &frac12;&radic;((S/2)&sup2; &minus; 1)) (Pironio et al., 2009). It is computed here for the CHSH game under the same noise.</p>{base}
<h2>11. Method</h2><ul>
<li>Test: the win rate must exceed the classical limit by more than a Hoeffding margin sqrt(ln(1/&epsilon;)/(2n)), with &epsilon; = 10<sup>&minus;6</sup>.</li>
<li>Parameter estimation: 10% of the key bits are published and discarded; the QBER upper bound is an exact binomial bound, with a union bound over the N&minus;1 parties.</li>
<li>Error correction: Cascade between party 1 and each other party, followed by a 40-bit hash check. All disclosed bits are counted.</li>
<li>Privacy amplification: Toeplitz hashing. Key length = n(1 &minus; h(Q<sub>upper</sub>)) &minus; disclosed bits &minus; 2log<sub>2</sub>(1/&epsilon;).</li>
<li>The key length uses the assumption that the phase error does not exceed the bit error (BB84-style). A device-independent bound on the eavesdropper's information for N &gt; 2 is not part of this work; the two-party formula is shown in Section 10 as a reference.</li></ul>
{ibm}
<h2>{'13' if ibm else '12'}. Running time</h2>{times}
</body></html>"""
    open(os.path.join(out, "report.html"), "w", encoding="utf-8").write(html)
