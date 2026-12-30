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
