# Language Detection Logic for Ashwam Journaling

A lightweight, deterministic, and dependency-free language detector designed for short, messy, code-switched text (English, Hindi, Hinglish).

## 🧠 Engineering Approach & Design Decisions

### 1. Why a Deterministic, Rule-Based System?
Given the constraints (short text, no paid APIs, deterministic requirement), a rule-based system was chosen over Machine Learning models for several reasons:
*   **Determinism**: Rules guarantee the same output for the same input, which is critical for debugging downstream pipelines.
*   **Cold Start**: Works immediately without a large training corpus.
*   **Predictability**: It is easier to explain *why* a specific snippet was labeled "Hinglish" (e.g., "contains 3 specific Hinglish stopwords") than to interpret a neural net's softmax output.
*   **Performance**: Extremely low latency and memory footprint compared to loading an NLP model (e.g., fastText or spaCy).

### 2. Architecture: Two-Stage Detection
The problem is decomposed into two distinct stages to maximize signal accuracy:

*   **Stage 1: Script Detection (The "Hard" Signal)**
    *   Uses Unicode ranges to strictly classify text as `latin`, `devanagari`, or `mixed`.
    *   **Design Choice**: Neutral characters (emojis, numbers, punctuation) are strictly ignored during this phase. This prevents a snippet like "100% !!!" from being misclassified based on noise.

*   **Stage 2: Language Identification (The "Soft" Signal)**
    *   Once script is known, we apply dictionary heuristics tailored to that script.
    *   **For Devanagari**: It is almost certainly Hindi. We check for Latin tokens to detect "Mixed" language.
    *   **For Latin**: This is the hardest challenge (English vs. Hinglish). I implemented a "Ratio of Explanation" model.
        *   We count hits against curated `English` and `Hinglish` stopword lists.
        *   We calculate support: `(hits / total_tokens)`.
        *   We use a **threshold-based classification**: If Hinglish signals > 15% of the explained tokens, we lean towards Hinglish.

### 3. Handling Ambiguity & Tradeoffs

*   **Tradeoff: Precision vs. Recall on Common Words**
    *   *Challenge*: Words like **"to"**, **"me"**, **"is"**, **"bus"** exist in both English and Hinglish with different meanings.
    *   *Decision*: I explicitly biased these towards **English**.
    *   *Reasoning*: In this dataset context, English is the dominant structure. Labeling "Go to school" as Hinglish because of "to" (Hinglish *toh*) is a worse failure mode than missing a subtle Hinglish "Main to gaya" (I *toh* walked).
    *   *Mitigation*: We only override this bias if strong unique Hinglish markers (e.g., *hai, mein, aaj*) are also present.

*   **Tradeoff: Dictionary Size vs. Robustness**
    *   *Decision*: Use a small, high-precision list of ~50-100 words rather than a massive dictionary.
    *   *Reasoning*: A massive dictionary increases the chance of false positives due to short slang clashes. We focus on "functional" words (pronouns, auxiliary verbs) which are almost always present in natural sentences, even short ones.

## 🛠 Usage

### Prerequisites
*   Python 3.7+
*   **Zero external dependencies** (uses standard library `re`, `unicodedata`, `json`, `argparse`).

### Running the Tool
```bash
python3 lang_detect.py --in texts.jsonl --out lang.jsonl
```

### Running Tests
Comprehensive unit tests cover edge cases (empty strings, Korean text, heavy emoji usage).
```bash
python3 -m unittest discover tests
```

## 🔍 Evaluation & Limitations

*   **Code-Switching Sensitivity**: The current threshold (0.15) captures most code-switching (e.g., "Kal appointment hai"), but might miss very subtle mixes where the Hinglish word is not a stopword (e.g., "Nice *start* yaar" - if 'yaar' wasn't in list).
*   **Typos**: The system currently requires exact matches. A user typing "headaache" will be missed.
    *   *Improvement*: Implement Levenshtein distance for fuzzy matching against the dictionary.
*   **Context Blindness**: The system looks at bag-of-words. It doesn't use N-grams to detect structure (e.g., "Verb + Hai" pattern). Adding bigram support would be the next logical upgrade.

## 📂 Project Structure

```
.
├── lang_detect.py                 # CLI Entry point
├── language_detection_tool/
│   ├── __init__.py
│   └── detector.py                # Core logic (Detector class)
├── tests/
│   └── test_detector.py           # Unit tests
├── texts.jsonl                    # Input dataset
└── README.md                      # Documentation
```
