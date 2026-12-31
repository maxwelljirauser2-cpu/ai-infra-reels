"""Writes storyboards/AIxxx.json and publishing_queue.json for the prepared lessons.

    python tools/build_lessons.py

Existing queue entries keep their status, so running this again never resets a published lesson.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from lesson_kit import (A, C, CH, CMP, D, H, K, N, Q, S, SERIES, build_storyboard, dedupe_key)  # noqa: E402

L = []  # (n, category, title, objective, scenes, caption, quiz)


def lesson(n, cat, title, objective, scenes, caption, quiz=False):
    L.append((n, cat, title, objective, scenes, caption, quiz))


# ------------------------------------------------------------------------------------------ AI basics
lesson(1, "ai_basics", "What is AI?", "Define AI as software that finds patterns in data and predicts.", [
    H("What is AI?", "Software that learns patterns from data", "brain",
      "You use AI every day, maybe without noticing. So what actually is it?"),
    C("Artificial Intelligence", "Software that does tasks that normally need human judgment.",
      "Artificial intelligence is software that does tasks we usually think need human judgment. Things like reading text, spotting problems, or recommending what to watch.",
      example="Spam filters, voice assistants, fraud alerts", icon="brain"),
    D([("Data", "database", "What it learns from"), ("Model", "brain", "Finds the patterns"), ("Prediction", "bulb", "The answer it gives")],
      "Most modern AI follows one pattern. It takes in data, a model finds patterns in that data, and then it gives you a prediction.",
      sync=["data", "model", "prediction"]),
    K("AI is software that finds patterns in data, then predicts.",
      "Remember this. AI is software that finds patterns in data, and uses them to predict."),
], "What is AI, really? In one line: software that finds patterns in data, then predicts. Day 1 of AI for Infrastructure Engineers.")

lesson(2, "ai_basics", "AI, ML and Deep Learning", "Show how AI, machine learning and deep learning nest.", [
    H("AI, ML, Deep Learning", "Three terms, one nesting", "network",
      "People say AI, ML, and deep learning as if they mean the same thing. They do not."),
    C("Machine Learning", "Software that learns rules from examples, instead of being given every rule.",
      "Machine learning is the part of AI where software learns its rules from examples, instead of a person writing every rule by hand.",
      icon="gear"),
    D([("Artificial Intelligence", "brain", "The big idea"), ("Machine Learning", "gear", "Learns from data"),
       ("Deep Learning", "network", "Uses neural networks")],
      "Think of three circles, one inside the other. The largest is artificial intelligence. Inside it sits machine learning. And inside that is deep learning.",
      sync=["artificial", "machine", "deep"]),
    K("Deep learning is inside machine learning, which is inside AI.",
      "Remember the nesting. Deep learning sits inside machine learning, which sits inside AI."),
], "AI, machine learning, deep learning: they are nested, not the same. Deep learning sits inside ML, which sits inside AI.")

lesson(3, "ai_basics", "What is an AI model?", "Explain a model as a file of learned numbers you load and run.", [
    H("What is an AI model?", "The file that holds what was learned", "doc",
      "You keep hearing the word model. What is it, in engineering terms?"),
    C("Model", "A file of numbers that turns an input into a prediction.",
      "An AI model is, at its core, a big file of numbers. Give it an input, and those numbers turn it into an output, such as a label, a score, or a sentence.",
      example="Input: a log line. Output: normal or error", icon="doc"),
    A(("Compiled program", "You do not edit it. You run it.", "code"), ("Trained model", "You load it and send it inputs.", "brain"),
      "For an engineer, it is a bit like a compiled program. You do not edit it by hand. You load it, send it inputs, and read the results."),
    K("A model is a file of learned numbers that you load and run.",
      "So remember, a model is a file of learned numbers that you load and run."),
], "An AI model is a file of learned numbers. You load it, send it inputs, and read the outputs. Much like running a compiled program.")

lesson(4, "ai_basics", "Training vs inference", "Separate the heavy one-time training from per-request inference.", [
    H("Training vs inference", "Two very different workloads", "gear",
      "When people say AI is expensive, which part do they mean? Training, or inference?"),
    C("Inference", "Using an already trained model to answer new inputs.",
      "Training is when a model learns from lots of data. Inference is when you use the finished model to answer a new input.",
      icon="bolt"),
    CMP(("Training", ["Learns from data", "Heavy compute", "Done once in a while"]),
        ("Inference", ["Uses the trained model", "Runs on every request", "Runs all day"]),
        "Training is rare, needs heavy compute, and produces the model. Inference happens on every request, and it is what your users actually hit."),
    K("Train once, then run inference again and again.",
      "Remember, you train once, then you run inference again and again."),
], "Training builds the model. Inference uses it. Different workloads, different infrastructure needs.")

lesson(5, "ai_basics", "Rules vs learning", "Contrast hand-written rules with rules learned from examples.", [
    H("Rules or learning?", "Two ways to build software", "code",
      "How would you detect a spam email? You could write rules. Or you could let software learn them."),
    C("Learning from data", "The program finds the rules itself from examples.",
      "In traditional software, a person writes the rules. In machine learning, you give examples, and the software works out the rules itself.",
      icon="brain"),
    CMP(("Written rules", ["You code every rule", "Easy to explain", "Breaks on new cases"]),
        ("Learned rules", ["Found from examples", "Copes with messy input", "Needs good data"]),
        "Written rules are easy to explain, but they break when something new appears. Learned rules cope better with messy input, but they depend on good data."),
    K("When rules are too hard to write, let examples teach.",
      "Remember, when rules are too hard to write by hand, let examples teach the software."),
], "Hand-written rules or rules learned from data? Each has a place. Knowing which to use is the skill.")

lesson(6, "ai_basics", "Neural networks", "Describe a neural network as layers of simple math.", [
    H("Neural networks", "Layers of simple math", "network",
      "Neural networks power most modern AI. What is actually inside one?"),
    C("Neural network", "Layers of simple units that pass numbers forward.",
      "A neural network is layers of simple math units. Each one takes numbers in, does a small calculation, and passes the result on.",
      example="Loosely inspired by the brain", icon="network"),
    D([("Input layer", "database", "Raw numbers in"), ("Hidden layers", "network", "Find patterns"), ("Output layer", "bulb", "The prediction")],
      "Data enters at the input layer. It passes through hidden layers that pick out patterns. And the output layer gives the prediction.",
      sync=["input", "hidden", "output"]),
    K("A neural network is many layers of simple math that find patterns.",
      "So a neural network is just many layers of simple math, working together to find patterns."),
], "Inside a neural network: an input layer, hidden layers, and an output layer. Simple math, stacked.")

lesson(7, "ai_basics", "Parameters", "Explain parameters as the learned numbers and why they cost memory.", [
    H("What are parameters?", "The numbers a model tunes", "gear",
      "You will hear that a model has seven billion parameters. What does that mean?"),
    C("Parameter", "A number inside the model that is adjusted during training.",
      "A parameter is one number inside a model. During training, these numbers are adjusted again and again, until the predictions improve.",
      icon="gear"),
    A(("Mixing desk", "Many knobs, tuned for one sound", "gear"), ("Model", "Billions of numbers tuned to fit data", "brain"),
      "Picture a huge mixing desk with billions of knobs. Training turns each knob a tiny bit, until the output sounds right."),
    K("Parameters are the learned numbers. More of them need more memory.",
      "Remember, parameters are the learned numbers, and more of them means more memory."),
], "A parameter is one learned number inside a model. Large models have billions, which is why they need so much memory.")

lesson(8, "ai_basics", "Narrow vs general AI", "Set expectations: today's AI is a specialist tool.", [
    H("Narrow vs general AI", "What AI can and cannot do today", "eye",
      "Will AI replace every engineer next year? First, let us separate two ideas."),
    C("Narrow AI", "AI built for a kind of task, and good only within it.",
      "Almost all AI in use today is narrow AI. It is trained for a kind of task, and it works well inside that boundary.",
      icon="chip"),
    CMP(("Narrow AI", ["A kind of task", "Available today", "Spam filter, translator"]),
        ("General AI", ["Any task, like a person", "Not available today", "Still a research goal"]),
        "General AI would handle any intellectual task, the way a person can. That is still a research goal, not a product you can deploy."),
    K("Treat today's AI as a specialist tool.",
      "So treat today's AI as a specialist tool, not as a general colleague."),
], "Narrow AI is here. General AI is still a research goal. Use today's AI as a specialist tool.")

lesson(9, "ai_basics", "Garbage in, garbage out", "Data quality sets the ceiling for a model.", [
    H("Garbage in, garbage out", "Data quality decides the result", "database",
      "Your model gives strange answers. Before you blame the model, look at what you fed it."),
    C("Training data", "The examples a model learns from. Its quality sets the limit.",
      "A model only knows what its training data shows it. If the data is wrong, biased, or incomplete, the model learns that too.",
      icon="database"),
    S(["Is it accurate?", "Is it complete?", "Does it match real use?"],
      "Before you train, ask three questions. Is the data accurate? Is it complete? And does it match what the model will see in production?",
      sync=["accurate", "complete", "production"], title="Check your data"),
    K("Check the data first, before you blame the model.",
      "Remember, check the data first, before you blame the model."),
], "Garbage in, garbage out. Three questions to ask about your data before you train anything.")

lesson(10, "ai_basics", "Why AI now", "Name the three ingredients behind the recent AI boom.", [
    H("Why is AI everywhere now?", "Three things came together", "bolt",
      "AI has existed for decades. So why does it feel like it arrived overnight?"),
    C("The AI boom", "More data, faster hardware, and better methods.",
      "AI research is decades old. It took off recently because three things arrived at the same time.", icon="bolt"),
    S(["More data online", "Faster chips, such as GPUs", "Better algorithms"],
      "First, there is far more data, thanks to the internet. Second, chips like GPUs became much faster at the math. Third, better algorithms made training large networks practical.",
      sync=["data", "chips", "algorithms"], title="What changed"),
    K("Data, hardware, and better methods made modern AI practical.",
      "Remember, data, hardware, and better methods came together. That made modern AI practical."),
], "AI is decades old. Data, faster chips, and better algorithms are why it feels new.")

lesson(11, "ai_basics", "Why GPUs", "Explain why neural networks run on GPUs.", [
    H("Why does AI need GPUs?", "Parallel math at scale", "chip",
      "Why do AI servers need GPUs, when your CPUs are already fast?"),
    C("GPU", "A chip built to do many simple calculations at once.",
      "A GPU, or graphics processing unit, is built to do thousands of simple calculations at the same time.", icon="chip"),
    CMP(("CPU", ["Few powerful cores", "Good at varied tasks", "Runs your OS"]),
        ("GPU", ["Thousands of small cores", "Good at matrix math", "Trains and runs models"]),
        "A CPU has a few powerful cores, and handles varied work. A GPU has thousands of small cores, which suit the matrix math inside neural networks."),
    K("Neural networks are mostly matrix math, and GPUs do it in parallel.",
      "Remember, neural networks are mostly matrix math, and GPUs do that math in parallel."),
], "CPU for varied work. GPU for massive parallel math. That is why AI servers have GPUs.")

lesson(12, "ai_basics", "Quiz: AI, ML, DL", "Check the AI, ML, deep learning nesting.", [
    H("Quick quiz: AI levels", "Test yourself in 20 seconds", "bulb", "Quick quiz time. One question, three options."),
    Q("Which one sits inside machine learning?", ["Artificial intelligence", "Deep learning", "Spreadsheet formulas"], 2,
      "Which of these sits inside machine learning? Artificial intelligence, deep learning, or spreadsheet formulas? Think for a moment. Here is the answer: deep learning."),
    C("Deep learning", "Machine learning that uses neural networks with many layers.",
      "Deep learning is machine learning that uses neural networks with many layers. So it sits inside machine learning, which sits inside AI.",
      icon="network"),
    K("AI contains ML, and ML contains deep learning.", "So the order is AI, then machine learning, then deep learning."),
], "Quick quiz: which one sits inside machine learning? Answer in the comments, then watch to check.", quiz=True)

# ------------------------------------------------------------------------------------------ Machine learning
lesson(13, "machine_learning", "Supervised learning", "Explain learning from labeled examples.", [
    H("Supervised learning", "Learning from labeled examples", "tag",
      "How does a model learn to spot spam? Someone has to show it examples first."),
    C("Supervised learning", "Learning from examples that already have the right answer.",
      "In supervised learning, every training example comes with the correct answer, called a label. The model learns to predict that label.",
      icon="tag"),
    D([("Labeled examples", "tag", "Input plus answer"), ("Training", "gear", "Finds the pattern"), ("Predictions", "bulb", "On new data")],
      "You start with labeled examples, such as emails marked spam or not spam. Training finds the pattern. Then the model makes predictions on new emails.",
      sync=["labeled", "training", "predictions"]),
    K("Supervised learning means learning from known answers.",
      "Remember, supervised learning means learning from examples that already have answers."),
], "Supervised learning: examples come with the right answer. The model learns to predict it.")

lesson(14, "machine_learning", "Unsupervised learning", "Explain finding structure without labels.", [
    H("Unsupervised learning", "Finding structure without labels", "search",
      "What if you have thousands of log lines, and nobody has labeled them?"),
    C("Unsupervised learning", "Finding patterns in data that has no labels.",
      "In unsupervised learning, there are no labels. The model looks at raw data and finds structure on its own.", icon="search"),
    A(("Sorting loose cables", "Group similar ones, no labels needed", "gear"), ("Clustering", "The model groups similar data points", "chart"),
      "It is like sorting a pile of unlabeled cables by length and type. You group similar things together. In machine learning, this is called clustering."),
    K("No labels? A model can still group similar things.",
      "Remember, without labels, a model can still find groups of similar things."),
], "No labels, no problem. Unsupervised learning finds groups in raw data, such as similar log lines.")

lesson(15, "machine_learning", "Reinforcement learning", "Explain learning by trial and reward.", [
    H("Reinforcement learning", "Learning by trial and reward", "bolt",
      "How do you teach a program to play a game, when nobody can label every move?"),
    C("Reinforcement learning", "An agent learns by trying actions and earning rewards.",
      "In reinforcement learning, an agent tries actions in an environment. Good results earn a reward, so it improves with practice.",
      icon="bolt"),
    D([("Agent", "brain", "Picks an action"), ("Environment", "server", "Responds"), ("Reward", "check", "Good or bad")],
      "The agent takes an action. The environment responds. And a reward tells the agent how well it did. Then the loop repeats.",
      sync=["agent", "environment", "reward"]),
    K("Reinforcement learning improves through rewards, not labels.",
      "Remember, reinforcement learning improves through rewards, not labels."),
], "Reinforcement learning: try, get a reward, improve. No labels needed.")

lesson(16, "machine_learning", "Classification vs regression", "Tell category prediction from number prediction.", [
    H("Classification or regression?", "Pick a category or predict a number", "chart",
      "Two common prediction jobs sound similar, but they answer different questions."),
    C("Classification", "Predicts a category, such as spam or not spam.",
      "Classification predicts a category. For example, is this email spam, or not?", icon="tag"),
    CMP(("Classification", ["Predicts a category", "Spam or not spam", "Alert or no alert"]),
        ("Regression", ["Predicts a number", "Disk usage next week", "Response time in ms"]),
        "Regression predicts a number instead. For example, how full will this disk be next week? A category means classification. A number means regression."),
    K("A category is classification. A number is regression.",
      "Remember, a category is classification, and a number is regression."),
], "Classification predicts a category. Regression predicts a number. Which one is your problem?")

lesson(17, "machine_learning", "Overfitting", "Explain overfitting and why testing on unseen data matters.", [
    H("What is overfitting?", "Great in training, poor in real life", "chart",
      "A model scores ninety-nine percent in testing, then fails in production. Why?"),
    C("Overfitting", "The model memorizes training data instead of learning the pattern.",
      "Overfitting is when a model memorizes its training examples, instead of learning the general pattern. It looks great in training, then fails on new data.",
      icon="chart"),
    A(("Memorizing answers", "Aces last year's exam only", "doc"), ("Overfit model", "Perfect on old data, poor on new", "brain"),
      "It is like a student who memorizes last year's exam answers. They ace the practice paper, but struggle when the questions change."),
    K("Judge a model on data it has never seen.", "Remember, always judge a model on data it has never seen."),
], "Overfitting: a model that memorizes instead of learning. Always test on data it has never seen.")

lesson(18, "machine_learning", "Train, validate, test", "Explain the three data splits.", [
    H("Train, validate, test", "Three splits of your data", "chart",
      "How do you know a model really works? You split your data into three parts."),
    C("Data split", "Separate data for learning, tuning, and final checking.",
      "Each part of the split has a different job, and mixing them up gives you scores you cannot trust.", icon="database"),
    S(["Train: the model learns", "Validate: tune the settings", "Test: one honest score"],
      "First, the training set is where the model learns. Next, the validation set helps you tune settings. Finally, the test set gives one honest score, so keep it untouched until the end.",
      sync=["training", "validation", "test"], title="Three jobs"),
    K("Never test a model on the data it trained on.", "Remember, never test a model on the data it trained on."),
], "Train, validate, test. Three data splits, three jobs. Keep the test set untouched until the end.")

lesson(19, "machine_learning", "False alarms vs missed alerts", "Explain false positives and false negatives with alerting.", [
    H("False alarms vs misses", "Two kinds of wrong", "shield",
      "Your AI alerting tool pages you at three in the morning for nothing. Or worse, it stays quiet during an outage."),
    C("False positive", "The model raises an alert when nothing is wrong.",
      "A false positive is a false alarm. The model says there is a problem, but there is not.", icon="bolt"),
    CMP(("False positive", ["Alert, but all is fine", "Wastes on-call time", "Causes alert fatigue"]),
        ("False negative", ["Problem, but no alert", "Real issue is missed", "Outage may go unseen"]),
        "A false negative is the opposite. A real problem happens, and the model stays silent. Tuning a detector means balancing the two."),
    K("Every detector trades false alarms against missed problems.",
      "Remember, every detector trades false alarms against missed problems."),
], "False alarm or missed alert? Every detector trades one for the other. Know which hurts more for your service.")

lesson(20, "machine_learning", "Anomaly detection", "Explain anomaly detection on infrastructure metrics.", [
    H("Anomaly detection", "Spot what looks unusual", "eye",
      "No one can watch every dashboard all day. So how can software notice something odd?"),
    C("Anomaly detection", "Finding data points that differ from the normal pattern.",
      "Anomaly detection means finding data that does not fit the normal pattern.",
      example="CPU spike at 3 AM when it is usually idle", icon="eye"),
    D([("Metrics", "chart", "CPU, latency, errors"), ("Learn normal", "brain", "Baseline from history"), ("Flag outliers", "eye", "Alert the team")],
      "Take your metrics, such as CPU and latency. The model learns what normal looks like from history. Then it flags anything that strays far from that baseline.",
      sync=["metrics", "normal", "flags"]),
    K("Learn what normal looks like, then flag what is not.",
      "Remember, learn what normal looks like, then flag what is not."),
], "Anomaly detection: learn what normal looks like, then flag what is not. A natural fit for infrastructure metrics.")

lesson(21, "machine_learning", "Features", "Explain features as the inputs a model learns from.", [
    H("What are features?", "The inputs a model looks at", "tag",
      "To predict a disk failure, what would you feed the model? That choice is called features."),
    C("Feature", "One measurable input the model uses to decide.",
      "A feature is one measurable input. For a server, features might be CPU use, memory, and errors per minute.",
      example="CPU %, memory, error count", icon="tag"),
    D([("Raw data", "database", "Logs and metrics"), ("Features", "tag", "Counts and averages"), ("Model", "brain", "Learns from them")],
      "Raw data is rarely fed in as it is. You turn it into features, such as averages or counts. The model then learns from those features.",
      sync=["raw", "features", "model"]),
    K("Features are the inputs a model learns from. Choose them well.",
      "Remember, features are the inputs a model learns from, so choose them carefully."),
], "Features are the inputs a model learns from. For servers: CPU, memory, error counts. Choose them well.")

lesson(22, "machine_learning", "Quiz: learning types", "Check which learning type fits unlabeled data.", [
    H("Quick quiz: learning types", "Test yourself in 20 seconds", "bulb", "Quick quiz time. Think about the data you have."),
    Q("You have logs with no labels. Which fits?", ["Supervised learning", "Unsupervised learning", "Reinforcement learning"], 2,
      "You have thousands of log lines and no labels. Which kind of learning fits best? Supervised, unsupervised, or reinforcement? Here is the answer: unsupervised, because there are no labels to learn from."),
    C("Labels", "The known right answers attached to examples.",
      "Supervised learning needs labels. Unsupervised learning does not, so it can group or flag data on its own.", icon="tag"),
    K("Labels mean supervised. No labels means unsupervised.",
      "Remember, labels mean supervised, and no labels means unsupervised."),
], "Quick quiz: thousands of unlabeled logs. Which type of learning fits? Answer in the comments.", quiz=True)

# ------------------------------------------------------------------------------------------ Generative AI
lesson(23, "generative_ai", "Generative AI", "Define generative AI and contrast it with predictive AI.", [
    H("What is generative AI?", "AI that creates new content", "bulb",
      "ChatGPT, Copilot, image generators. What do they have in common?"),
    C("Generative AI", "Models that create new text, images, code, or audio.",
      "Generative AI creates new content. It can write text, produce images, generate code, or synthesize audio.", icon="bulb"),
    CMP(("Predictive AI", ["Labels or scores data", "Spam or not spam", "Forecasts a number"]),
        ("Generative AI", ["Creates new content", "Writes an email", "Drafts a script"]),
        "Older machine learning mostly classified or predicted. Generative AI produces something new, such as a draft email, or a first version of a script."),
    K("Generative AI produces new content from patterns it learned.",
      "Remember, generative AI produces new content from patterns it learned in training."),
], "Predictive AI labels and forecasts. Generative AI creates. Both are machine learning.")

lesson(24, "generative_ai", "What is an LLM?", "Define a large language model.", [
    H("What is an LLM?", "Large Language Model, explained", "chat",
      "LLM is everywhere in the news. Here is what it means, in plain words."),
    C("LLM", "A Large Language Model, trained on huge amounts of text.",
      "LLM stands for large language model. It is a neural network trained on a huge amount of text, so that it can work with language.",
      icon="chat"),
    CH("Explain DNS in one sentence.", "DNS turns names like example.com into IP addresses, so computers can find each other.",
       "You type a prompt, and the model writes a reply. Here, it explains DNS in one sentence.",
       prompt_label="You", reply_label="LLM"),
    K("An LLM is a neural network trained on large amounts of text.",
      "Remember, an LLM is a neural network trained on large amounts of text, to produce language."),
], "LLM means Large Language Model: a neural network trained on huge amounts of text.")

lesson(25, "generative_ai", "Tokens", "Explain tokens as the unit models read and bill by.", [
    H("What is a token?", "How models read text", "tag",
      "Models do not read words the way you do. They read tokens."),
    C("Token", "A small chunk of text, often a word or part of one.",
      "A token is a small chunk of text, often a word or part of a word. Models read and write one token at a time.", icon="tag"),
    N("~4 letters", "A rough English token length, as a rule of thumb",
      "As a rough rule of thumb, one token is about four English letters. Providers set limits, and bill, by tokens, not by words.", icon="tag"),
    K("Tokens are what models read, limit, and are billed by.",
      "Remember, tokens are what models read, what limits apply to, and what you are billed by."),
], "A token is a chunk of text, roughly four English letters. Limits and bills are counted in tokens.")

lesson(26, "generative_ai", "Context window", "Explain the context window as the limit of what the model can see.", [
    H("Context window", "A model's working space", "doc",
      "You paste a long log into a chatbot, and it forgets the start. Why?"),
    C("Context window", "The most tokens a model can consider at one time.",
      "The context window is the maximum number of tokens a model can look at in one go. It covers your prompt, and its reply.",
      icon="doc"),
    A(("Whiteboard", "Only so much fits on it", "doc"), ("Context window", "Prompt and reply share the space", "brain"),
      "Think of a whiteboard. Only so much fits. When it is full, older text has to go, and the model can no longer see it."),
    K("If it is not in the context window, the model cannot see it.",
      "Remember, if something is not in the context window, the model cannot see it."),
], "Context window: the most text a model can see at once. Long logs may not fit.")

lesson(27, "generative_ai", "Next-token prediction", "Explain how an LLM writes one token at a time.", [
    H("How does an LLM write?", "One token at a time", "chat",
      "An LLM can write a whole page. How does it do that?"),
    C("Next-token prediction", "The model picks a likely next token, then repeats.",
      "At its core, an LLM predicts the next token. It picks a likely one, adds it to the text, and then predicts again.",
      icon="chat"),
    S(["Read the prompt", "Predict the next token", "Add it, then repeat"],
      "It reads the prompt. It predicts the next token. Then it adds that token to the text, and repeats until the reply is done.",
      sync=["reads", "predicts", "adds"], title="Writing a reply"),
    K("An LLM writes by predicting one token at a time.",
      "Remember, an LLM writes by predicting one token at a time."),
], "An LLM writes by predicting the next token, again and again. That is the whole loop.")

lesson(28, "generative_ai", "Temperature", "Explain temperature as a randomness setting.", [
    H("What is temperature?", "A dial for randomness", "gear",
      "Ask the same question twice, and you may get two different answers. Temperature is one reason."),
    C("Temperature", "A setting that controls how random the output is.",
      "Temperature is a setting that controls how random the model's choices are.", icon="gear"),
    CMP(("Low temperature", ["More consistent answers", "Sticks to likely tokens", "Good for scripts"]),
        ("High temperature", ["More varied wording", "Takes more chances", "More risk of errors"]),
        "At low temperature, the model sticks to the most likely tokens, so answers are consistent. That suits scripts and configs. At high temperature, it takes more chances, which helps brainstorming, but errors are more likely."),
    K("Low temperature for precision. Higher for ideas.",
      "Remember, use low temperature for precision, and higher temperature for ideas."),
], "Temperature controls randomness. Low for scripts and configs, higher for brainstorming.")

lesson(29, "generative_ai", "Hallucinations", "Explain hallucinations and the habit of verifying.", [
    H("AI hallucinations", "Confident, fluent, and wrong", "cross",
      "An AI tool gives you a command that looks perfect. But does it exist?"),
    C("Hallucination", "Output that sounds right, but is false or made up.",
      "A hallucination is an answer that sounds confident and fluent, but is false or invented. The model is not lying. It is predicting likely text.",
      icon="cross"),
    CH("What does Repair-ServerAutomatically do?", "Repair-ServerAutomatically scans a server, fixes common faults, and restarts failed services.",
       "Ask about a command that does not exist, and a model may still describe it, in detail. Always verify commands before you run them.",
       prompt_label="You", reply_label="LLM"),
    K("Fluent does not mean correct. Verify before you run.",
      "Remember, fluent does not mean correct. Verify before you trust, and before you run."),
], "That cmdlet looks real. It is not. AI can invent commands with total confidence, so verify before you run.")

lesson(30, "generative_ai", "Quiz: generative AI", "Check temperature versus context window.", [
    H("Quick quiz: GenAI", "Test yourself in 20 seconds", "bulb", "Quick quiz time. One question about how LLMs behave."),
    Q("Which setting makes output more random?", ["Context window", "Temperature", "Token count"], 2,
      "Which setting makes a model's output more random? Context window, temperature, or token count? Here is the answer: temperature."),
    C("Temperature", "Higher values give more varied, less predictable output.",
      "Higher temperature lets the model pick less likely tokens. That gives more varied output, but a higher risk of mistakes.",
      icon="gear"),
    K("Temperature controls randomness. The context window controls what it sees.",
      "Remember, temperature controls randomness, and the context window controls how much the model can see."),
], "Quick quiz: which setting makes an LLM's output more random? Answer in the comments.", quiz=True)


def main():
    out_dir = ROOT / "storyboards"
    out_dir.mkdir(exist_ok=True)
    qfile = ROOT / "publishing_queue.json"
    old = {}
    if qfile.is_file():
        old = {e["id"]: e for e in json.loads(qfile.read_text(encoding="utf-8"))["queue"]}
    queue = []
    force = "--force" in sys.argv[1:]
    for n, cat, title, objective, scenes, caption, quiz in L:
        sb = build_storyboard(n, cat, title, objective, scenes, caption, quiz=quiz)
        path = out_dir / f"{sb['queue_id']}.json"
        if path.is_file() and not force:
            # storyboards/ is the source of truth once written (edits from the lesson editor live there)
            sb = json.loads(path.read_text(encoding="utf-8"))
            title = sb["title"]
        else:
            path.write_text(json.dumps(sb, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        entry = {"id": sb["queue_id"], "series": SERIES[cat], "category": cat, "episode": n, "topic": title, "topic_en": title,
                 "template": sb["template"], "dedupe_key": dedupe_key(title), "status": "pending"}
        if sb["queue_id"] in old:
            entry = {**old[sb["queue_id"]], **{k: entry[k] for k in ("series", "category", "episode", "topic", "topic_en", "template", "dedupe_key")}}
        queue.append(entry)
    qfile.write_text(json.dumps({"schema_version": "1.0", "project": "ai-infra-reels", "page": "PowerShell Academy", "queue": queue},
                                indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(L)} storyboards and the queue")


if __name__ == "__main__":
    main()
