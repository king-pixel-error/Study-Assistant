import re, math, random
import numpy as np
import pandas as pd
from collections import Counter
import matplotlib.pyplot as plt

class StudyAssistant:
    def __init__(self):
        self.deadzones = {
            'the','is','in','and','to','of','a','an','for','with','on','by',
            'this','that','are','be','as','it','from','or','which'
        }
    def _splatter_sentences(self, txt):
        txt = txt.strip().replace("\n", "  ")
        blob = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])", txt)
        if len(blob) == 1:
            blob = re.split(r"(?<=[.!?])\s+", txt)
        return [s.strip() for s in blob if s.strip()]

    def _chop(self, text):
        return re.findall(r"[A-Za-z0-9\+\-#_]+", text.lower())
    def _noise(self, wrdz, dud):
        bag = Counter(w for w in wrdz if w not in dud and len(w) > 1)
        if not bag:
            return {}
        ceiling = max(bag.values())
        out = {}
        for w, c in bag.items():
            out[w] = (c / ceiling) * math.log(c + 1)
        return out
    def summary(self, blob, keep=6):
        if not blob or not blob.strip():
            return "uhh... there's nothing here dude."
        sents = self._splatter_sentences(blob)
        wrdz  = self._chop(blob)
        foo   = self._noise(wrdz, self.deadzones)
        scoring_list = []
        for chunk in sents:
            chunk_w = self._chop(chunk)
            val = sum(foo.get(w, 0) for w in chunk_w)
            L = len(chunk_w) or 1
            scoring_list.append((chunk, val / L))
        selection = sorted(scoring_list, key=lambda x: x[1], reverse=True)[:keep]
        chosen_set = {x[0] for x in selection}
        final_form = []
        for s, _ in scoring_list:
            if s in chosen_set:
                final_form.append(s)
        if not final_form:
            final_form = sents[:keep]
        return " ".join(final_form)
    def s_flash(self, text, grab=10):
        sents = self._splatter_sentences(text)
        tokens = self._chop(text)
        freq = Counter(t for t in tokens if t not in self.deadzones and len(t) > 2)
        if not freq:
            return []
        picks = [w for w, _ in freq.most_common(min(20, len(freq)))]
        stash = []
        for line in sents:
            m = re.search(r'([A-Z]?[a-zA-Z0-9_\- ]{1,40})\s+(is|are|means|refers to|are called)\s+(.*)', line, flags=re.I)
            if m:
                sub = m.group(1).strip()
                ans = m.group(3).strip().rstrip('.')
                stash.append((f"So what's {sub} ?", ans))
                if len(stash) >= grab:
                    return stash[:grab]
        for k in picks:
            Q = f"Explain '{k}' in your own chaotic words?"
            A = None
            for line in sents:
                if re.search(r'\b' + re.escape(k) + r'\b', line, flags=re.I):
                    A = line
                    break
            if not A:
                A = f"{k}: bro idk, it's important tho."
            stash.append((Q, A))
            if len(stash) >= grab:
                return stash[:grab]
        x = 0
        while len(stash) < grab:
            stash.append((f"Q{x}", "random filler answer."))
            x += 1
        return stash[:grab]

    def s_bank(self, text, nn=20):
        sents = self._splatter_sentences(text)
        tokens = self._chop(text)
        freq = Counter(w for w in tokens if w not in self.deadzones and len(w) > 2)
        topz = [w for w, _ in freq.most_common(30)]
        bucket = []
        for line in sents:
            if len(bucket) >= nn:
                break
            m = re.search(r'([A-Za-z0-9_\- ]{1,50})\s+(is|are|means|refers to|are called)\s+(.*)', line, flags=re.I)
            if m:
                sub = m.group(1).strip()
                hint = m.group(3).strip().rstrip('.')
                bucket.append({
                    "type": "short",
                    "question": f"Define {sub}, with no crying.",
                    "answer_hint": hint
                })
        idx = 0
        while len(bucket) < nn and idx < len(topz):
            t = topz[idx]
            idx += 1
            match = next((ln for ln in sents if re.search(r'\b'+re.escape(t)+r'\b', ln, flags=re.I)), None)
            if match:
                hint = match if len(match) < 120 else match[:117] + "..."
                distract_pool = [x for x in topz if x != t]
                if len(distract_pool) >= 3:
                    others = random.sample(distract_pool, 3)
                else:
                    others = distract_pool[:3]
                opts = [hint] + [f" unrelated but sounds cool: {x}" for x in others]
                random.shuffle(opts)
                bucket.append({
                    "type": "mcq",
                    "question": f"Which option screams '{t}'?",
                    "options": opts,
                    "answer_hint": hint
                })
            else:
                bucket.append({
                    "type": "short",
                    "question": f"Explain '{t}' without panicking.",
                    "answer_hint": f"basically talk about {t}."
                })
        key_topics = topz[:5]
        for t in key_topics:
            if len(bucket) >= nn:
                break
            bucket.append({
                "type": "long",
                "question": f"Talk about '{t}' like it's a TED talk. (16 marks)",
                "answer_hint": "Definition, importance, cool examples."
            })
        for line in sents[:5]:
            if len(bucket) >= nn:
                break
            bucket.append({
                "type": "tf",
                "question": f"True or False: {line.rstrip('.')}",
                "answer_hint": "check ur notes lmao."
            })

        return bucket[:nn]

    def s_exam(self, bank):
        smol = [q for q in bank if q.get("type") in ("short","mcq","tf")]
        bigg = [q for q in bank if q.get("type") in ("long","short","mcq")]
        if len(smol) < 10:
            smol = smol + [q for q in bank if q not in smol]
        two = smol[:10]
        longz = bigg[:5]
        while len(longz) < 5 and bank:
            ref = bank[len(longz) % len(bank)]
            longz.append({"type": "long","question": ref.get("question", "Discuss this") + " also elaborate for no reason (16 marks)","answer_hint": ref.get("answer_hint", "")})
        return {"2marks": two, "16marks_choices": longz}

    def s_score(self, older, newest, gshow=True):
        if older is None:
            older = []
        seq = list(older) + [newest]
        xaxis = list(range(1, len(seq)+1))
        if older:
            base = float(np.mean(older[-3:]))
            diff = float(newest) - base
        else:
            diff = float(newest)
        out = {
            "avg_past_3": float(np.mean(older[-3:])) if older else None,
            "now": float(newest),
            "upgrade": float(diff)
        }
        if gshow:
            plt.figure(figsize=(8,4))
            plt.plot(xaxis, seq, marker='o')
            plt.title("ur score graph thing")
            plt.grid(True)
            for a,b in zip(xaxis, seq):
                plt.text(a, b+0.5, f"{b:.1f}%")
            plt.ylim(0, 105)
            plt.show()

        return out
    def summarize(self, notes: str, max_sentences: int = 6) -> str:
        return self.summary(notes, keep=max_sentences)

    def make_flashcards(self, notes: str, n: int = 10):
        return self.s_flash(notes, grab=n)

    def generate_question_bank(self, notes: str, n: int = 20):
        return self.s_bank(notes, nn=n)

    def predict_exam_paper(self, question_bank):
        return self.s_exam(question_bank)

    def evaluate_performance(self, past_scores, current_score, show_plot=True):
        res = self.s_score(past_scores, current_score, gshow=show_plot)
        prev_avg = res["avg_past_3"]
        improvement = res["upgrade"]
        print("EVALUATION SUMMARY:")
        print("previous_avg_last3:", prev_avg)
        print("current_score:", res["now"])
        print("improvement_over_avg_last3:", improvement)
        return {"previous_avg_last3": prev_avg,"current_score": res["now"],"improvement_over_avg_last3": improvement}

if __name__ == "__main__":
    buddy = StudyAssistant()
    notes_blob = """Machine learning is the subset of artificial intelligence (AI) focused on algorithms that can “learn” the patterns of training data and, subsequently, make accurate inferences about new data. This pattern recognition ability enables machine learning models to make decisions or predictions without explicit, hard-coded instructions.

Machine learning has come to dominate the field of AI: it provides the backbone of most modern AI systems, from forecasting models to autonomous vehicles to large language models (LLMs) and other generative AI tools.

The central premise of machine learning (ML) is that if you optimize a model’s performance on a dataset of tasks that adequately resemble the real-world problems it will be used for—through a process called model training—the model can make accurate predictions on the new data it sees in its ultimate use case.

Training itself is simply a means to an end: generalization, the translation of strong performance on training data to useful results in real-world scenarios, is the fundamental goal of machine learning. In essence, a trained model is applying patterns it learned from training data to infer the correct output for a real-world task: the deployment of an AI model is therefore called AI inference.

Deep learning, the subset of machine learning driven by large—or rather, “deep”—artificial neural networks, has emerged over the past few decades as the state-of-the-art AI model architecture across nearly every domain in which AI is used. In contrast to the explicitly defined algorithms of traditional machine learning, deep learning relies on distributed “networks” of mathematical operations that provide an unparalleled ability to learn the intricate nuances of very complex data. Because deep learning requires very large amounts of data and computational resources, its advent has coincided with the escalated importance “big data” and graphics processing units (GPUs).   

The discipline of machine learning is closely intertwined with that of data science. In a sense, machine learning can be understood as a collection of algorithms and techniques to automate data analysis and (more importantly) apply learnings from that analysis to the autonomous execution of relevant tasks.

The origin of the term (albeit not the core concept itself) is often attributed to Arthur L. Samuel’s 1959 article in IBM Journal, “Some Studies in Machine Learning Using the Game of Checkers.” In the paper’s introduction, Samuel neatly articulates machine learning’s ideal outcome: “a computer can be programmed so that it will learn to play a better game of checkers than can be played by the person who wrote the program.”1

Machine learning vs. artificial intelligence
Though “machine learning” and “artificial intelligence” are often used interchangeably, they are not quite synonymous. In short: all machine learning is AI, but not all AI is machine learning.

In the popular imagination, “AI” is usually associated with science fiction—typically through depictions of what’s more properly called artificial general intelligence (AGI), like HAL 9000 in 2001: A Space Odyssey or Ava in Ex Machina—or, more recently, with generative AI. But “artificial intelligence” is a catch-all term for any program that can use information to make decisions or predictions without active human involvement.

The most elementary AI systems are a series of if-then-else statements, with rules and logic programmed explicitly by a data scientist.  At the simplest level, even a rudimentary thermostat is a rules-based AI system: when programmed with simple rules like 

IF room_temperature < 67, THEN turn_on_heater

and 

IF room_temperature > 72, THEN turn_on_air_conditioner

the thermostat is capable of autonomous decision-making without further human intervention. At a more complex level, a large and intricate rules-based decision tree programmed by medical experts could parse symptoms, circumstances and comorbidities to aid diagnosis or prognosis.2

Unlike in expert systems, the logic by which a machine learning model operates isn’t explicitly programmed—it’s learned through experience. Consider a program that filters email spam: rules-based AI requires a data scientist to manually devise accurate, universal criteria for spam; machine learning requires only the selection of an appropriate algorithm and an adequate dataset of sample emails. In training, the model is shown sample emails and predicts which are spam; the error of its predictions is calculated, and its algorithm is adjusted to reduce error; this process is repeated until the model is accurate. The newly trained ML model has implicitly learned how to identify spam.

As the tasks an AI system is to perform become more complex, rules-based models become increasingly brittle: it’s often impossible to explicitly define every pattern and variable a model must consider. Machine learning systems have emerged as the dominant mode of artificial intelligence because implicit learning patterns from the data itself is inherently more flexible, scalable and accessible.
   humanize this text"""
    print("dumping notes...\n", notes_blob.strip(), "\n")
    sm = buddy.summarize(notes_blob, max_sentences=5)
    print("Summary is: ",sm)
    print(" FLASHCARDS \n")
    fz = buddy.make_flashcards(notes_blob, n=8)
    for idx, item in enumerate(fz, 1):
        qq, aa = item
        print(f"[{idx}] {qq}\n    -> {aa}\n")
    print("GENERATING QUESTIONS...\n")
    qb = buddy.generate_question_bank(notes_blob, n=12)
    for i, q in enumerate(qb, 1):
        print(f"{i}) ({q['type']}) {q['question']}")
        if q.get("options"):
            for opt in q["options"]:
                print("     >", opt)
        print("     hint:", q.get("answer_hint", "??"), "\n")
    print("~~~ EXAM PAPER PREDICTION ~~~\n")
    pred = buddy.predict_exam_paper(qb)
    print("== TWO MARKERS ==")
    for i, q in enumerate(pred["2marks"], 1):
        print(f" {i}. [{q['type']}] {q['question']}")
    print("\n== CHOICE SECTION ==")
    for i, q in enumerate(pred["16marks_choices"], 1):
        print(f" {i}. {q['question']}")
    print("\nSCORE MACHINE INIT \n")
    old_scores = [55.0, 60.0, 62.5] 
    new_score = 70.0
    eval_blob = buddy.evaluate_performance(old_scores, new_score, show_plot=True)
    df_fc = pd.DataFrame(fz, columns=["The Q", "The A"])
    df_qb = pd.DataFrame(qb)
    print("\nFLASH PREVIEW\n", df_fc.head().to_string(index=False))
    print("\nQB PREVIEW\n", df_qb[['type', 'question']].head().to_string(index=False))
