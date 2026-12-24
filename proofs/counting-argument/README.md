# The counting argument: no lossless method shortens every file

Lean 4.37.1, core library only. No `sorry`, no axiom of our own, no `native_decide`.
The axioms used are the standard ones of Lean: `propext`, `Classical.choice`, `Quot.sound`.

| In words | Theorem | What is assumed |
| --- | --- | --- |
| No lossless method shortens every file of one length. | `Counting.s5a` | the method is lossless on files of that length |
| Of all files of one length, at most 2^(d+1) - 1 can be stored in d bits or less. | `Counting.s5b` | the same |
| This limit is reached by some method, so it cannot be lowered in general. | `Counting.s5b_tight` | d + 1 is at most the length |
| If a lossless method makes some file shorter, it makes another file longer. Files are whole bytes. | `Counting.s5c_bytes` | the method is lossless on all files, and its results are whole bytes |

A file is a list of bits. "Lossless" means that two different files never get the same result, so the original can be
found again from the result alone.

## What this does not say

- It does not say how many files get longer, or by how much. One extra byte can be enough.
- It says nothing about lossy methods.
- It says nothing about a decoder that holds other information, for example a dictionary or a model. That information counts as part of the size.
- It is no measurement of any program.

## Check it yourself

Install [elan](https://github.com/leanprover/elan), then run in this folder:

    lake build                          # must succeed and list the axioms
    lake env leanchecker Counting Bytes # must exit with 0
    lake env lean MustFail.lean         # must fail: false variants
    lake env lean MustFailBytes.lean    # must fail: false variants

The Lean statements were compared with these sentences by a second role of the laboratory, which did not write the proof.
The header of `Counting.lean` is older than that comparison and still says "not yet reviewed". We left the file as it is,
because the comparison was made on exactly these bytes. The two working notes that the header names are not published.

Code licence: Apache-2.0. Text: CC BY 4.0.
