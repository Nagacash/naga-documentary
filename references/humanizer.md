# Humanizer pass for narration scripts

Run this on `script.txt` before the voiceover is generated. It removes the wording that makes a script sound machine-written. It does not change facts, names, dates or meaning.

Based on the de-AI rules (Wikipedia's "Signs of AI writing"). Works in English and German.

## What to change

1. **Cut puffery.** Delete claims of importance the script does not prove. "Ein Meilenstein der Musikgeschichte", "prägte eine ganze Generation", "a testament to", "a pivotal moment".
2. **Use "ist" and "hat", "is" and "has".** Not "dient als", "stellt dar", "fungiert als", "serves as", "stands as".
3. **Cut tacked-on "-ing" or "dabei"-clauses that add judgment.** ", was den Erfolg unterstreicht", ", highlighting its importance". Give the point its own sentence with the fact, or drop it.
4. **No "nicht nur X, sondern auch Y" and "nicht X, sondern Y".** State Y.
5. **Lists of three only when there are three real items.** Two or four are fine.
6. **Name the source or cut the claim.** No "Experten zufolge", "Berichten zufolge", "experts agree", when there is no named source.
7. **Cut the vocabulary list.** German: bahnbrechend, einzigartig, nahtlos, vielfältig, facettenreich, tiefgreifend, unterstreicht, hebt hervor, fördert, vereint, prägt, zeugt von, ein Stück Geschichte, tauchen wir ein, lassen Sie uns, es ist wichtig zu beachten. English: delve, tapestry, testament, intricate, pivotal, crucial, vibrant, underscore, showcase, foster, multifaceted, leverage, additionally.
8. **No chatbot residue.** "Gerne!", "Hier ist", "Ich hoffe, das hilft", "Let me know if", "Would you like".
9. **No closing moral or summary line** that restates the video. The last sentence adds information.
10. **Vary sentence length and openers.** Do not open every line with the same word or structure.
11. **Keep the upstream style.** If the script was written under a house style or another skill, keep its voice. Remove only the tells above.
12. **Never invent a fact.** If a cut removes something the viewer needs, keep a short factual sentence or flag the gap in brackets for the author.

## Do not

- Swap a banned word for a synonym of equal weight. Rewrite the sentence or remove it.
- Add typos or slang to sound human. Plain, clean prose is fine.
- Treat correct grammar or a formal tone as an AI sign.
- Change dates, names, numbers or the claim being made.

## Checklist

- No hits from the vocabulary list (rule 7)
- No "nicht nur / nicht X, sondern" or "not just / not X, but" constructions
- No claim of importance without a fact behind it
- No source-less "Experten", "experts", "reports"
- Last sentence adds information and does not restate
- Dates, names and numbers match the source notes
- Each sentence is speakable in one breath at the voiceover pace
