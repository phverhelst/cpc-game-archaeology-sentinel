"""Matches the BBC version's routines to their translations in the CPC version.

Anchors: the 6502 zero page lives at &0800-&08FF on the CPC, so a routine's sequence of zero-page
references (in order) reappears in its translation as references to &08xx. A routine is placed where the
first refs of its sequence occur, in order and contiguously, in the CPC code; it is unique or ambiguous.

    python3 translation/match.py        -> build/match.json and a summary
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import bbc, cpc

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def bbc_zp(routine):
    return [(i, bbc.operand_value(i)) for i in routine if i['mode'] in bbc.MODES_ZP]


def run(prefix=8):
    cins = cpc.instructions()
    cz = [(k, i['word'] & 0xFF) for k, i in enumerate(cins) if i['word'] is not None and 0x800 <= i['word'] < 0x900]
    seq = [v for _, v in cz]
    found = {}
    for name, rout in bbc.routines().items():
        z = bbc_zp(rout)
        if len(z) < 4:
            found[name] = dict(status='too few zero-page refs', bbc=rout[0]['addr'], nzp=len(z))
            continue
        pat = [v for _, v in z[:prefix]]
        n = len(pat)
        hits = [p for p in range(len(seq) - n + 1) if seq[p:p + n] == pat]
        if len(hits) == 1:
            k = cz[hits[0]][0]
            # the routine's start: back up from the first zp-referencing instruction is not exact; record both
            found[name] = dict(status='unique', bbc=rout[0]['addr'], cpc_first_ref=cins[k]['addr'], nzp=len(z))
        else:
            found[name] = dict(status='ambiguous' if hits else 'not found', bbc=rout[0]['addr'], nzp=len(z),
                               hits=[cins[cz[h][0]]['addr'] for h in hits[:5]])
    return found


if __name__ == '__main__':
    f = run()
    json.dump(f, open(os.path.join(HERE, 'build', 'match.json'), 'w'), indent=1)
    from collections import Counter
    print(Counter(v['status'] for v in f.values()))
    uniq = sorted((v['bbc'], v['cpc_first_ref'], k) for k, v in f.items() if v['status'] == 'unique')
    mono = sum(1 for a, b in zip(uniq, uniq[1:]) if b[1] > a[1])
    print('unique matches in BBC order that are also in CPC order: %d of %d pairs' % (mono, len(uniq) - 1))
    for b, c, k in uniq[:12]:
        print('  BBC &%04X -> CPC &%04X  %s' % (b, c, k))
