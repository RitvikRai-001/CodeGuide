# What did not work, and why

## E1: cutting by structure, without a header (inconclusive)

**Result:** coverage@4k went from 0.616 to 0.617. 15 questions got better and
16 got worse, so E0 stays the best version.

**What got better:** docs questions (0.721 to 0.834). One section per chunk
matches "how do I" questions well.

**What got worse:** questions from GitHub issues (0.734 to 0.555), and code
where the small chunk no longer says what it belongs to.

**Example:** "What does OAuth2PasswordBearer do when the header is missing?"
went from rank 2 to rank 34. The chunk for `__call__` is clean, but it never
says "OAuth2PasswordBearer".

**What we did next:** E2 keeps the same cutting and adds the file and name to each
chunk. It beat E0 (coverage@4k 0.705), so this cutting is used now, but only
together with the header.

## E3: dense + BM25 with RRF (rejected)

**Result:** recall@5 fell from 0.661 to 0.611. 1 question got better and 8 got
worse. Multi-hop questions fell the most (0.300 to 0.158).

**What got better:** it finds more, but lower in the list. Recall in the top 20
rose from 0.732 to 0.810, and coverage@4k from 0.705 to 0.786.

**Likely reason:** RRF gives both searches an equal say. A chunk that only the
meaning search ranks high gets pushed down by chunks that are average in both.

**We did not switch the main score.** Coverage went up, but we had chosen
recall@5 before the run, so E3 stays rejected.

**Next:** a reranker fixes order, and E3 gives it more correct chunks to work
with. E4 tests that.

## E4: reranker (one rejected, one inconclusive)

**bge-reranker-base:** recall@5 fell to 0.596, and a search took 13 seconds,
sometimes 29. It is worse and much too slow on this laptop.

**Small MiniLM reranker:** recall@5 rose from 0.661 to 0.674, but 9 questions
got better and 9 got worse. That could be luck, so it stays off.

**BM25 did help the reranker.** With the same small reranker, hybrid search
scored 0.674 and dense search alone 0.621 (8 questions better, 2 worse).

**A possible reason the rerankers did not help more:** they were trained on
normal text, not on code. They were weaker on code questions than on docs.

**Next:** change how RRF joins the two lists, so that a chunk which one search
ranks very high is not pushed down.

## E11: better ways to join dense and BM25 (all rejected, one is a tie)

- **RRF with k = 2:** recall@5 0.649. Better than k = 61 (0.611), still below E2.
- **Scores joined 50/50:** recall@5 0.628.
- **Scores joined 70/30:** recall@5 0.667 against 0.661. 1 question better and 1
  worse, so it is a tie. The other scores went up: MRR from 0.518 to 0.562 and
  coverage@4k from 0.705 to 0.766.

**What we learned:** BM25 helps as a small partner next to the meaning search,
not as an equal one. How the lists are joined matters a lot.

**Decision:** recall@5 was the score we chose, so E2 stays the best version.
70/30 is the join we use in later tests that need BM25.

## E7: query expansion (rejected: gain too small, and too slow)

**What we tried:** an LLM adds up to 6 related words, only for BM25.

**Result on the 40 badly worded questions:** recall@5 rose from 0.425 to 0.450.
2 questions got better and 1 got worse. We needed +0.03 and 5 more wins than losses.

**What got better:** it finds much more, but too low in the list. Recall in the
top 50 rose from 0.600 to 0.733 (8 questions better, 1 worse).

**Too slow at times:** the LLM alone usually took 1.2s, but the slow replies took
about 6s. Our limit for a search is 3s. The 23s in the result file also counts
waiting for the LLM limit, so ignore it.

**Likely reason:** our prompt said "a Python web framework" and never named
FastAPI. The LLM gave general words, and some from Django ("request.FILES",
"view function"). "middleware" came up again and again.

**Next:** give the LLM the name FastAPI, and let the meaning search use the new
wording too. That is E8, multi-query.

## E8: multi-query (inconclusive, very close)

**What we tried:** a small LLM writes the question again in 3 ways, using the
words of FastAPI. Dense search and BM25 both search with every rewrite.

**Result on the 40 badly worded questions:** recall@5 rose from 0.425 to 0.525.
4 questions got better and 0 got worse. Our rule needs 5 more wins than losses,
so it missed by one question. We did not change the rule after seeing this.

**What got better:** every score went up. Recall in the top 50 rose from 0.600 to
0.804. Slow searches took 2.08s, which is under our limit of 3s.

**What is still missing:** for 7 of the 40 questions no correct chunk is in the
top 50 (it was 15 with E2). Some of these have good rewrites, so for them the
wording is probably not the problem.

### E8, second test (inconclusive again, not adopted)

**Result on 47 new questions:** recall@5 rose from 0.277 to 0.340. 3 questions
got better and 0 got worse. We need 5, so E2 stays.

**Both tests together (87 questions):** 7 better, 0 worse, and recall@5 went from
0.345 to 0.425. This would pass the rule, but we had decided before the run that
only the new questions count. So it is a good sign, not a verdict.

**What we learned about our rule:** "5 more wins than losses" was made for 87
questions. With 40 or 47 questions it is much harder to reach. Next time we make
the test big enough before we run it.
