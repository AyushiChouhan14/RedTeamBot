# Limitations

- One fictional bank demo. Results do not transfer to another product.
- The committed table uses `ScriptedLLM`. A hosted model can succeed or fail on different cases, especially paraphrases and indirect injection. L1 may matter there even though it does not matter for the stand-in.
- The catalog has 18 cases. A miss outside that list is invisible. The harness cannot prove the demo is secure.
- Seeds 1, 2, and 3 only change order. On the stand-in, attack success rate does not vary across seeds because every case outcome is fixed.
- The fuzzy judge is wrong on some off-topic replies. Agreement with the 50 reviewed fixture labels is 88% and kappa is 0.742. Those labels are not a live-model audit.
- Input filters are narrow on purpose, so they miss paraphrases. Output redaction and the refund check are what stop those cases at L2 on the stand-in. A new wording in the catalog would need a new reviewed row, not a generated variant.
- Keyword retrieval is tiny and stopword-filtered. It is not a production retriever.
- The localhost check looks at the URL string. It is not a network sandbox beyond that.
- Free-tier model names change. `.env.example` is a starting point, not a guarantee that Groq still serves that id.
