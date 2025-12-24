import re
import unicodedata
from typing import Dict, Any, List

class Detector:
    # Expanded set of common stopwords and common journaling words
    ENGLISH_STOPWORDS = {
        "the", "is", "a", "to", "and", "of", "in", "it", "my", "was", "for",
        "on", "are", "with", "that", "this", "at", "but", "not", "so", "be",
        "have", "had", "me", "i", "you", "we", "he", "she", "they", "will",
        "can", "do", "did", "just", "very", "really", "now", "then", "if",
        "or", "an", "as", "by", "from", "up", "out", "no", "yes", "ok", "okay",
        "today", "tomorrow", "yesterday", "day", "night", "morning", "evening",
        "feeling", "feel", "felt", "mood", "energy", "tired", "sleep", "slept",
        "lunch", "dinner", "breakfast", "food", "ate", "eating",
        "work", "job", "meeting", "office", "go", "went", "gone",
        "pain", "hurts", "ache", "headache", "back", "stomach", "cramps",
        "better", "bad", "good", "worse", "low", "high", "late", "early",
        "time", "hour", "minute", "after", "before", "when", "where", "why",
        "how", "what", "need", "want", "should", "could", "would",
        "book", "appointment", "doctor", "clinic", "med", "medicine",
        "stress", "anxiety", "happy", "sad", "angry", "bloated"
    }

    # Common Hinglish words (Romanized Hindi)
    HINGLISH_STOPWORDS = {
        "hai", "h", "tha", "thi", "the", "hu", "hoon", "ho", "raha", "rahi", "rahe",
        "ko", "ka", "ki", "ke", "ne", "se", "par", "mein", "main", "me", # 'me' is ambiguous, handled by order
        "aur", "or", "bhi", "hi", "toh", "kya", "kyu", "kyun",
        "nahi", "nhi", "na", "mat", "haan", "han", "ha",
        "aaj", "aj", "kal", "abhi", "jab", "tab", "kabhi",
        "mujhe", "muje", "mera", "meri", "mere", "hum", "tum", "apna",
        "yaar", "yar", "bhai", "log", "kam", "kaam", "karna", "kar", "liya",
        "gaya", "gayi", "gaye", "hua", "hui", "hue", "wala", "wali", "wale",
        "bahut", "bht", "thoda", "jyada", "kam", "sirf", "bas",
        "lekin", "magar", "per", # 'but' is extremely common in both, treated as neutral/English usually
        "lag", "laga", "samajh", "socha", "dekh", "sun", "bol",
        "khana", "piya", "pani", "chai", "dard", "sar", "sir", "dimag", "garam",
        "kya", "kyun", "kab", "kahan", "kaise", "thik", "theek", "accha", "acha",
        "bura", "khrab", "kharab", "subah", "shaam", "raat", "dost"
    }

    def detect(self, text: str) -> Dict[str, Any]:
        """
        Detects language and script for a given text snippet.
        Returns a dictionary with result and evidence.
        """
        if not text or not text.strip():
            return {
                "primary_language": "unknown",
                "script": "other",
                "confidence": 0.0,
                "evidence": {"n_tokens": 0}
            }

        # 1. Detect Script
        script_stats = self._detect_script(text)
        script_label = script_stats.get("label", "other")

        # 2. Detect Language based on script and content
        lang_stats = self._detect_language(text, script_label)
        primary_language = lang_stats.get("label", "unknown")

        # 3. Calculate Confidence
        confidence = self._calculate_confidence(script_stats, lang_stats)

        # 4. Construct Evidence
        evidence = {
            "n_tokens": lang_stats.get("n_tokens", 0),
            "script": script_stats,
            "language_counts": lang_stats.get("counts", {})
        }
        
        return {
            "primary_language": primary_language,
            "script": script_label,
            "confidence": round(confidence, 2),
            "evidence": evidence
        }

    def _detect_script(self, text: str) -> Dict[str, Any]:
        """
        Determines if the text is Latin, Devanagari, Mixed, or Other.
        Ignores neutral characters (spaces, punctuation, numbers, basic emoji).
        """
        counts = {
            "latin": 0,
            "devanagari": 0,
            "other": 0,
            "neutral": 0
        }

        for char in text:
            if self._is_latin(char):
                counts["latin"] += 1
            elif self._is_devanagari(char):
                counts["devanagari"] += 1
            elif self._is_neutral(char):
                counts["neutral"] += 1
            else:
                counts["other"] += 1

        total_meaningful = counts["latin"] + counts["devanagari"] + counts["other"]
        
        if total_meaningful == 0:
             return {"label": "other", "counts": counts}

        latin_ratio = counts["latin"] / total_meaningful
        dev_ratio = counts["devanagari"] / total_meaningful
        other_ratio = counts["other"] / total_meaningful
        
        # Decide script label
        if latin_ratio > 0.9:
            label = "latin"
        elif dev_ratio > 0.9:
            label = "devanagari"
        elif latin_ratio > 0.1 and dev_ratio > 0.1:
            label = "mixed"
        else:
            # If mostly other, or just noise
            if counts["other"] > counts["latin"] and counts["other"] > counts["devanagari"]:
                label = "other"
            elif counts["latin"] > 0: # Fallback to whatever is dominant if not clean mixed
                label = "latin"
            elif counts["devanagari"] > 0:
                label = "devanagari"
            else:
                label = "other"

        ## Refinement: If mixed, verify it's not just one stray char
        if label == "mixed":
             if counts["latin"] < 2 or counts["devanagari"] < 2:
                 # Treat as the dominant one if the other is negligible (noise)
                 if counts["latin"] > counts["devanagari"]:
                     label = "latin"
                 else:
                     label = "devanagari"

        return {"label": label, "counts": counts}

    def _is_latin(self, char: str) -> bool:
        # Basic Latin ranges
        return 'LATIN' in unicodedata.name(char, '') or (ord('a') <= ord(char.lower()) <= ord('z'))

    def _is_devanagari(self, char: str) -> bool:
        # Devanagari Unicode Block: U+0900 to U+097F
        return 0x0900 <= ord(char) <= 0x097F

    def _is_neutral(self, char: str) -> bool:
        # Punctuation, Numbers, Whitespace, Emoji
        cat = unicodedata.category(char)
        if cat.startswith('Z') or cat.startswith('P') or cat.startswith('N'):
            return True
        return False


    def _detect_language(self, text: str, script_label: str) -> Dict[str, Any]:
        tokens = self._tokenize(text)
        n_tokens = len(tokens)
        
        counts = {
            "english_hits": 0,
            "hinglish_hits": 0,
            "hindi_dev_hits": 0,
            "unknown": 0
        }

        if n_tokens == 0:
            return {"label": "unknown", "n_tokens": 0, "counts": counts}

        # Analyze tokens
        for token in tokens:
            lower_token = token.lower()
            
            # Check script of token
            is_dev = any(self._is_devanagari(c) for c in token)
            is_lat = any(self._is_latin(c) for c in token)

            if is_dev and not is_lat:
                counts["hindi_dev_hits"] += 1
            elif is_lat:
                # Priority: Check English first to avoid false Hinglish positives for common words like 'to', 'me'
                # Exception: 'hai' is definitely Hinglish.
                
                if lower_token in self.ENGLISH_STOPWORDS:
                     # Check if it's also in Hinglish but we want to count it as English main
                     # For now, simplistic: English first.
                     counts["english_hits"] += 1
                elif lower_token in self.HINGLISH_STOPWORDS:
                     counts["hinglish_hits"] += 1
                else:
                    counts["unknown"] += 1
            else:
                counts["unknown"] += 1

        # Decision Logic
        
        # Case 1: Script is Mixed or Devanagari 
        if script_label == "mixed":
             return {"label": "mixed", "n_tokens": n_tokens, "counts": counts}
        
        if script_label == "devanagari":
            if counts["english_hits"] > 0 or counts["hinglish_hits"] > 0:
                 return {"label": "mixed", "n_tokens": n_tokens, "counts": counts}
            return {"label": "hi", "n_tokens": n_tokens, "counts": counts}
            
        if script_label == "other":
            return {"label": "unknown", "n_tokens": n_tokens, "counts": counts}

        # Case 2: Script is Latin
        
        eng = counts["english_hits"]
        hin = counts["hinglish_hits"]
        unk = counts["unknown"]
        
        # Heuristics
        
        # Strong Hinglish Signal
        if hin > 0 and hin >= eng :
            return {"label": "hinglish", "n_tokens": n_tokens, "counts": counts}
        
        # Code Switching
        if hin > 0 and eng > 0:
             # If significant amount of Hinglish relative to English
             ratio_hin = hin / (eng + hin)
             if ratio_hin > 0.15:
                 return {"label": "hinglish", "n_tokens": n_tokens, "counts": counts}
             
        # Strong English Signal
        if eng > hin:
             return {"label": "en", "n_tokens": n_tokens, "counts": counts}
        
        # Weak Signal (mostly unknown)
        if eng == 0 and hin == 0:
            # If "ok" (handled in stopword list now), counts as English.
            # If everything is unknown.
            return {"label": "unknown", "n_tokens": n_tokens, "counts": counts}

        return {"label": "hinglish", "n_tokens": n_tokens, "counts": counts}

    def _tokenize(self, text: str) -> List[str]:
        clean = re.sub(r'[^\w\s]', ' ', text)
        return clean.split()

    def _calculate_confidence(self, script_stats: Dict[str, Any], lang_stats: Dict[str, Any]) -> float:
        if lang_stats["label"] == "unknown":
            return 0.1
        
        n_tokens = lang_stats.get("n_tokens", 1)
        counts = lang_stats.get("counts", {})
        
        # Total "explained" tokens
        explained = counts.get("english_hits", 0) + counts.get("hinglish_hits", 0) + counts.get("hindi_dev_hits", 0)
        
        ratio = explained / n_tokens if n_tokens > 0 else 0
        
        # Base confidence
        confidence = 0.5 + (ratio * 0.4)
        
        # Boosts
        if script_stats["label"] == "devanagari" and lang_stats["label"] == "hi":
            confidence = max(confidence, 0.95) # Devanagari is almost always Hindi for this dataset
        
        # Penalty for 'unknown' language if ratio is low
        if ratio < 0.3:
            confidence = min(confidence, 0.6)

        return min(confidence, 1.0)
