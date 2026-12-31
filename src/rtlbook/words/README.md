# The Farsi word lists

What `joined.py` splits joined words with, a word a line, sorted bytewise. Both are under the Apache License 2.0.

- **`fa-tesseract.txt`** (13,892 words), everyday words: the pieces a joined word may be split into. The word list inside
  Tesseract's Farsi model, `fas.traineddata` of [tessdata_best](https://github.com/tesseract-ocr/tessdata_best), unpacked with
  its own tools and otherwise unchanged. The model's SHA-256:
  `99e420969b5ddd2cb135b416316a7ed417c59c4faf9e0d28941348f6448114df`.
- **`fa-lilak.txt`** (85,838 words), a large list: a word in it is never split. From
  [Lilak](https://github.com/b00f/lilak), a Persian spelling dictionary by Mostafa Sedaghat Joo, at commit
  `4f1f426113e764ea099865232fd5e0fa34563c60`: the first field of each line of `src/data/lexicon`, each word once. Its licence
  notice: `LICENSE-lilak.txt`.
