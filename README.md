# Who receives bridged USDC?

Yitzchak Shmalo

## Abstract

Circle's transfer protocol moves the stablecoin USD Coin (USDC) between blockchains and records the sending and the receiving account. In 386,614 transfers among Ethereum, Arbitrum and Base from 1 August to 20 December 2026 the recipient is the sender in 30.6 per cent: in 83.8 per cent for key-holding accounts and 20.3 per cent for contracts. A rule that pairs a departure with an arrival at the same address is right in 98.8 per cent of its pairs and finds 28.1 per cent of all pairs. Trying the signing account as well finds 42.8 per cent, and adding the recipients the sender used on earlier days finds 75.5 per cent, at a precision of 99.1 per cent. The true pairs are those the protocol's fields join. Two addresses passing money back and forth carry 30.1 per cent of the value moved.

Paper: [who-receives-bridged-usdc.pdf](who-receives-bridged-usdc.pdf)

DOI: [10.5281/zenodo.25740487](https://doi.org/10.5281/zenodo.25740487)

## Programs and totals

Programs and totals for the paper of that name, by Yitzchak Shmalo. The data are the transfers made through
Circle's Cross-Chain Transfer Protocol among Ethereum, Arbitrum and Base from 1 August to 20 December 2026, read
from the AWS Public Blockchain Data.

Run everything from the top folder, with Python, pyarrow and numpy.

1. `wk5/run_cross.py` reads the bridge logs for a span of days, matches burns to mints and scores the
   same-address rule. It writes counts to `wk5/results/`.
2. `agg/agg.py` collects the daily scores into `agg/days.json`.
3. `agg/payer_all.py` records, for each burn, whether the recipient is the sender or the signer of the
   transaction. Its last column (who paid tokens into the transaction) is not used in the paper: on Ethereum the
   token transfer table stores addresses in 32-byte words and the comparison finds nothing.
4. `agg/code_split.py` asks public nodes whether each sender is a contract.
5. `agg/final_nums.py`, `agg/signer_cov.py`, `agg/fwd_who.py` and `agg/final2.py` give the figures in the tables.
6. `agg/sample_signer.py` draws the 60 burns whose signer was compared with a public node.
7. `agg/pair_check.py`, `agg/pair_chain.py` and `agg/pair_eth2.py` check the two addresses that carry the most
   value. `pair_chain.py` settles the Base side; `pair_eth2.py` redoes the Ethereum side, where the
   table stores addresses in 32-byte words.
8. `agg/signer_rule.py` runs the rule and then tries the signer for the burns left unmatched. It writes
   `agg/signer_rule.json`; the totals of the run are in `results/signer_rule.json`.
9. `agg/dest_check.py` repeats both passes offering only the burns bound for the three chains. Its totals are in
   `results/offered_burns.json`.
10. `agg/history.py` adds the third pass, which accepts an arrival at an earlier recipient of the sender, and
    the comparison that accepts any address. Its totals are in `results/history.json`.
11. `agg/breadth.py` splits the signer pass by the number of different senders the signer has signed for; the
   totals are in `results/breadth.json`.

The folder holds totals only. The per-burn records can be rebuilt with the programs from the public data.
