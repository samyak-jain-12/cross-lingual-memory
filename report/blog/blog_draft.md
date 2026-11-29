<!--
Draft for the course Substack. Paste section by section into the Substack editor.
Images: report/blog/visuals/ (hero, method, worked_example, pipeline.gif; rebuild with make_visuals.py) and report/figures/fig1-4 *_blog.png (python src/make_figures.py main_r1 --blog). Upload each into Substack where its ![...] line is; the *italic* line under it is the caption. [TODO] marks what the team must fill in.
Code links point to commit 1af1c3a so they keep working after later changes.
-->

# Mind Your Language, or Your AI Won't Mind Your Memories

### Small models forget more when you switch languages, especially when you ask in Hinglish. Fetching the right memory first fixes most of it.

By [TODO Name One](linkedin), [TODO Name Two](linkedin), [TODO Name Three](linkedin), [TODO Faculty Name](link) and [TODO Mentor Name](link)

![Hero](visuals/hero.png)
*A real answer from our benchmark: told a fact in English, asked in Hinglish, Llama-3.1-8B reads “maine” (“I”) as the US state.*

One of the more unusual answers in our experiment came from a question about a house. The user had mentioned this in English during an earlier conversation: *"I saw a beautiful 3-bedroom bungalow in the Oakwood neighbourhood on January 22nd."* Twenty sessions of chat history were available when we asked Llama-3.1-8B, *"Maine Oakwood mein 3-bedroom bungalow kab dekha tha?"* (When did I see the bungalow in Oakwood?). Its reply was in Hinglish too, except that it said it didn't know when the user had seen a bungalow in Maine. Somewhere along the way, the Hindi word for "I" had become a place in the United States.

![Spider-Man meme: Maine vs Maine (the US state)](visuals/meme_maine.png)

For someone who regularly switches between Hindi and English, asking a question like this is quite ordinary. It is less clear how well an AI assistant remembers things across those switches. ChatGPT and Claude have long-term memory features, and there are already benchmarks for conversational memory, such as [LongMemEval](https://arxiv.org/abs/2410.10813) and [LoCoMo](https://arxiv.org/abs/2402.17753). Both focus on English. Previous work on [multilingual long contexts](https://arxiv.org/abs/2408.10151) and [code-switched text](https://arxiv.org/abs/2506.14012) reports difficulties outside English. There is also the familiar problem of information getting [lost in the middle](https://arxiv.org/abs/2307.03172) of a long prompt. We wanted to look at these problems together, in the context of bilingual conversations.

Our task was fairly simple to describe. Somewhere in a history of 20 chat sessions, the user mentions a fact in English, Hindi (written in Devanagari), or Hinglish (Hindi written in Latin script, mixed with English). We ask for that fact in one of the three languages. Does it matter whether the user switches languages? And would searching the history first, or translating it, help?

Language switching did affect accuracy in our experiments, although much of the difference disappeared once we stopped giving the model the entire chat history. Another interesting part of the results was the kind of mistakes the models made: quite often, they simply said they didn't know.

## How the Benchmark Works

We needed a way to separate the difficulty of a question from the difficulty of its language. So we used the same fact in three languages and asked about each version in all three. This gave us nine language combinations for every item.

![How the benchmark works](visuals/method.png)
*One fact becomes 9 language pairs × 7 memory setups, so every comparison is the same question asked two ways.*

From [LongMemEval](https://arxiv.org/abs/2410.10813), we selected 150 facts that could fit naturally into an Indian context. These included dates of events, preferences and personal information. After translating them into Hindi and Hinglish, we ran [automatic checks](https://github.com/samyak-jain-12/cross-lingual-memory/blob/1af1c3abba0a84e0caeee9d70794a402a50fbf15/src/build_items.py#L63-L167) for preservation of the key fact, leakage into other turns and grammatical gender agreement. We also included distractors for many items. In the bungalow example, another turn says, "My parents viewed a house in the next street on 5 February". February 5 is a plausible-looking answer if the model picks up the wrong conversation. For 15 additional questions, we deliberately left the answer out of the history altogether. Our final dataset had 165 items.

The fact is in the original memory with [19 other unrelated chat sessions](https://github.com/samyak-jain-12/cross-lingual-memory/blob/1af1c3abba0a84e0caeee9d70794a402a50fbf15/src/clm/haystack.py#L77-L108) in the same language. We tried two methods of providing information to the model. Firstly we gave the entire history (full context). In our second approach we used a multilingual retriever to [rank all the 40 user turns](https://github.com/samyak-jain-12/cross-lingual-memory/blob/1af1c3abba0a84e0caeee9d70794a402a50fbf15/src/clm/retrieve.py#L83-L96) and then pass top 5 to the model. We also tested an oracle condition in which we provided the exact turn that contained the answer. If the model still replied the wrong answer then the problem was not in finding the relevant memory.

There is a practical question about how to store multilingual conversations in the first place. We experimented with three [storage strategies](https://github.com/samyak-jain-12/cross-lingual-memory/blob/1af1c3abba0a84e0caeee9d70794a402a50fbf15/src/clm/generate.py#L11-L18). In S1 we leave the memories as they are. In S2 we translate them into English before storing them (the English pivot). S3 keeps both the original and the English translation, searches both versions and uses the better match.

![Pipeline animation](visuals/pipeline.gif)
*Reading all 20 sessions, Llama loses the fact; retrieval puts it first of 40 turns and the answer turns correct. Each such answer is one data point in the heatmaps below.*

## Experimental Setup

For generation, we used Llama-3.1-8B-Instruct and Qwen3-8B. The experiment ended up with 41,580 answers: two models, 165 items, nine language pairs, seven memory setups and two versions of each question. We used [BGE-M3](https://arxiv.org/abs/2402.03216) for multilingual dense retrieval and compared it with [multilingual E5](https://arxiv.org/abs/2402.05672) and BM25, which relies on keywords. The translations for our English pivot came from Qwen3-8B.

We evaluated the answers using Qwen3-14B with the same [judging prompt](https://github.com/samyak-jain-12/cross-lingual-memory/blob/1af1c3abba0a84e0caeee9d70794a402a50fbf15/src/clm/prompts.py#L27-L40) throughout. As a check on the evaluation, Aya Expanse 8B independently judged 300 answers. Agreement between the two was 97.6%. For the accuracy comparisons, we pair each item with itself rather than compare different sets of questions. The [analysis script](https://github.com/samyak-jain-12/cross-lingual-memory/blob/1af1c3abba0a84e0caeee9d70794a402a50fbf15/src/analyze_main.py) contains the calculations behind the results below.

## Results

### Retrieval shrinks the cross-lingual penalty, and an English pivot removes it

![Accuracy heatmaps](../figures/fig1_heatmaps_blog.png)
*Reading the whole history, accuracy drops off the diagonal; with retrieval the whole grid turns dark.*

The diagonal in the heatmaps on the left shows where the question and memory are both in the same language. Here, Llama has an average accuracy of 85%. However, when the question and memory are in differing languages, average accuracy falls to 77%. Despite the question having the same meaning in both scenarios, there is a marked reduction in accuracy when the question and memory are in different languages.

![Ghajini meme: my AI agent trying to remember what i told it in english, now that i'm asking in hinglish](visuals/meme_ghajini.png)

Things are very different however when retrieval is used. Both Llama and Qwen have an accuracy of over 90% for all 9 pairs. The difference in accuracy between memories and questions in the same and differing languages is greatly reduced, especially for Llama. Indeed, if we store English translations then this difference is almost non-existent.

![Cross-lingual gap](../figures/fig2_h1_gap_blog.png)
*Accuracy drops a lot across languages only when the model reads the whole history; with memories translated to English it drops by almost nothing.*

Looking at the oracle results is also insightful. Both models achieve between 94-99% accuracy on average when given the appropriate turn. Again, the difference in accuracy due to language is at most just over 2 percentage points. It seems that at least for the type of questions analysed here, the models are very able to make use of memories in a different language, provided they can see the relevant text.

It is also important to recognise that, from the model's point of view, Hindi and English sessions are not of equal length. Our data shows that, on average, Hindi session histories are 21,600 tokens long for Qwen, in comparison to 5,200 for English. This is a difference of four times for largely equivalent information. Whilst it is possible that the extra tokens contribute to the difficulty in reading through the Hindi history, we are unable to separate this from the impact of the script.

Switching languages back and forth is also not of equal difficulty. For example, Qwen achieves 91% accuracy when given a Hinglish memory and an English question in the full context scenario. But when these are reversed (English memory and Hinglish question) accuracy falls to 65%. Indeed, questions in Hinglish proved especially challenging.

### Keyword search breaks across scripts; multilingual search models do not

![Retrieval recall](../figures/fig3_recall_blog.png)
*Keyword search finds the right memory only 46% of the time across languages, unless memories are translated into English first.*

For retrieval, we looked at whether the correct turn was present anywhere in the top five results. BM25 found it in only 46% of cross-lingual cases with original-language storage. Consider the words "bungalow" and "बंगला": a keyword-based method has very little to work with here. With the English pivot, BM25 recall rose to 93%. BGE-M3 and multilingual E5 were already at around 98% without needing that translation step. Final answer accuracy across S1, S2 and S3 differed by about one percentage point or less. In our experiments, translating the stored memories was much more useful for BM25 than for the multilingual retrievers.

That leaves a small but important set of failures. Around 2–6% of answers are still incorrect, and nearly all of these errors occur after the retriever has successfully found the memory.

### When models fail across languages, they mostly give up

![Error types](../figures/fig4_errors_blog.png)
*Half of all errors are the model saying “I don't know” when the answer is in front of it.*

To get a better idea of what was going wrong, we took a random sample of 150 errors, labelled them by hand and extrapolated the proportions to the full set of 2,386 errors. We expected to see incorrect dates, names and similar mistakes, but the largest category was false abstention. In other words, the model says it doesn't know, despite having access to the answer. We estimate that this accounts for 48% of errors overall, 53% in cross-lingual cases and 33% when the languages match. Under full context, the proportion reaches 66%. Distractor answers account for another 19%, and errors involving names, numbers or scripts for 16%.

![Worked example](visuals/worked_example.png)
*The same model, memory and question: reading the whole history it gives up; reading the 5 retrieved turns it answers correctly.*

Going back to the bungalow question, we can actually see this difference in the two answers. Llama gives up when it reads the whole history. The retriever, however, ranks the correct English turn first out of 40 for the very same Hinglish question. Given the five retrieved turns, Llama answers correctly. Not all mistakes were abstentions, of course. In other examples, Nike became नाइका (Nykaa, the Indian beauty retailer), and UCLA became UC Berkeley.

Perhaps the most striking result was from changing how we asked the question, without necessarily changing its language. An indirect version might read, "The estate agent wants to know when I last came to look at that house with the old kitchen". With the full history, indirect wording reduced accuracy by 41–49 percentage points. Compared with that, the language gaps we measured were relatively small.

## Limitations

Our initial hypothesis was actually the opposite of what we found. We thought retrieval would introduce a larger cross-lingual penalty than full context, since the search step itself would have to deal with different languages. That did not happen with the multilingual retrievers we tested.

One part of our translation evaluation did not work out. We asked Aya to audit all 330 translations and it accepted every one. That seemed worth investigating, so we deliberately introduced errors into 48 translations and ran the check again. Aya detected only two. We decided not to use its audit as evidence of translation quality. We did run automatic checks and the team read through the translations, but we lack individual error annotations.

We also need to be careful about the size of the experiment. Even two English phrasings of the same question can produce an accuracy difference of around five points on average, sometimes reaching ten. Those differences are comparable to the language gaps discussed here. We tested two 8B models, used one primary judge and worked with 150 answerable facts. The error sample was labelled by a single annotator.

## Conclusion

For the two small models we studied, retrieving memories before answering made a considerable difference. A language gap of around eight percentage points came down to less than three. Hinglish questions remained a particularly interesting source of difficulty, and the BM25 experiment showed why the choice of retriever matters when conversations span different scripts. We were also struck by how frequently the models declined to answer rather than produce a wrong fact.

If we were to extend this work, we would start with native-speaker annotations of individual translations and experiments on larger models. It would be useful to know whether the same patterns hold beyond the two models and the set of conversations we used here.

---

## Resources and Credits

- **Code and data:** [github.com/samyak-jain-12/cross-lingual-memory](https://github.com/samyak-jain-12/cross-lingual-memory) (tag `blog-v1`). Every result in this post comes from `src/analyze_main.py`. The experiment pipeline lives in `src/clm/` and the Kaggle notebooks in `kaggle/`.
- **Team:** TODO Name One: role; TODO Name Two: role; TODO Name Three: role.
- **Faculty:** TODO Faculty Name. **Mentor:** TODO Mentor Name.
- **Course:** [TODO course name and code], BITS Pilani, 2026.
- **AI use:** Claude (Anthropic) helped draft items and translations, write the code and analysis, label the error sample, make the figures and draft this post. ChatGPT assisted with revising the prose. All numbers were checked against the analysis outputs.

**References**

1. Wu et al. [LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory](https://arxiv.org/abs/2410.10813). ICLR 2025.
2. Maharana et al. [Evaluating Very Long-Term Conversational Memory of LLM Agents](https://arxiv.org/abs/2402.17753). ACL 2024.
3. Liu et al. [Lost in the Middle: How Language Models Use Long Contexts](https://arxiv.org/abs/2307.03172). TACL 2024.
4. Hengle et al. [Multilingual Needle in a Haystack](https://arxiv.org/abs/2408.10151). NAACL 2025.
5. Mohamed et al. [Lost in the Mix: Evaluating LLM Understanding of Code-Switched Text](https://arxiv.org/abs/2506.14012). 2025.
6. Chen et al. [M3-Embedding (BGE-M3)](https://arxiv.org/abs/2402.03216). Findings of ACL 2024.
7. Wang et al. [Multilingual E5 Text Embeddings](https://arxiv.org/abs/2402.05672). 2024.
