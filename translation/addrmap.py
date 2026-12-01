"""The map of data addresses from the BBC version to the CPC version, page by page (256 bytes), voted from
the matched routines (build/match.json): in each, every BBC data address and every CPC data address of the
routine's region vote for the offset between them; for each BBC page the offset with most votes wins.

    python3 translation/addrmap.py   -> build/addrmap.json, and the table
"""
import json, os, sys, collections, bisect
sys.path.insert(0, os.path.dirname(__file__))
import bbc, cpc
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build():
    match = json.load(open(os.path.join(HERE, 'build', 'match.json')))
    R = bbc.routines()
    pairs = sorted((v['cpc_first_ref'], k) for k, v in match.items() if v['status'] == 'unique')
    cins = cpc.instructions()
    caddr = [i['addr'] for i in cins]
    votes = collections.defaultdict(collections.Counter)
    for n, (start, name) in enumerate(pairs):
        end = pairs[n + 1][0] if n + 1 < len(pairs) else start + 0x400
        lo = bisect.bisect_left(caddr, start - 0x20)
        hi = bisect.bisect_left(caddr, end)
        cref = [i['word'] for i in cins[lo:hi] if i['word'] is not None and not 0x800 <= i['word'] < 0x900
                and not i['text'].startswith(('CALL', 'JP', 'JR', 'DJNZ'))]
        bref = [bbc.operand_value(i) for i in R[name] if i['mode'] in ('abs', 'absx', 'absy') and i['mnem'] not in ('JSR', 'JMP')]
        for b in set(bref):
            for c in set(cref):
                votes[b >> 8][c - b] += 1
    table = {}
    for page, cnt in sorted(votes.items()):
        (off, v), *rest = cnt.most_common(2) + [(None, 0)]
        table[page] = dict(offset=off, votes=v, runner_up=rest[0][1])
    return table


if __name__ == '__main__':
    t = build()
    json.dump({'%02X' % k: v for k, v in t.items()}, open(os.path.join(HERE, 'build', 'addrmap.json'), 'w'), indent=1)
    for p, v in t.items():
        print('BBC &%02X00-&%02XFF -> CPC &%04X  (offset %+06X, %d votes, next best %d)' % (p, p, (p << 8) + v['offset'], v['offset'], v['votes'], v['runner_up']))
