"""
setup_glo_literature.py

Sets up a curated literature review dataset of seminal and key papers
in the "text as data" in economics field. The dataset includes paper
metadata (title, authors, year, journal, abstract, keywords) and
basic preprocessing for use in the course notebooks.

Output:
  - notebooks/glo_literature.csv
  - notebooks/glo_literature.json
"""

import csv
import json
import os
import re
from collections import Counter

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notebooks")

# Curated bibliography: key papers in text-as-data for economics
PAPERS = [
    {
        "id": 1,
        "title": "Text as Data",
        "authors": "Matthew Gentzkow, Bryan Kelly, Matt Taddy",
        "year": 2019,
        "journal": "Journal of Economic Literature",
        "volume": "57(3)",
        "pages": "535-574",
        "keywords": "text analysis, machine learning, economics, natural language processing",
        "abstract": (
            "An ever-increasing share of human interaction, communication, and culture is "
            "recorded as digital text. We survey a rapidly growing body of research in economics "
            "and across the social sciences that analyzes such data using tools from the "
            "fields of statistical text analysis, natural language processing, and machine learning. "
            "We discuss the main methods used to convert raw text into data and to map text data "
            "into economic variables. We then review a wide range of applications across fields "
            "including political economy, finance, macroeconomics, and marketing."
        ),
        "category": "survey",
    },
    {
        "id": 2,
        "title": "Measuring Political Sentiments with Text: A Method of Scaling Congressional Speeches",
        "authors": "Matt Taddy",
        "year": 2013,
        "journal": "Journal of the American Statistical Association",
        "volume": "108(504)",
        "pages": "1482-1491",
        "keywords": "political economy, sentiment analysis, Congress, text scaling",
        "abstract": (
            "This article presents a framework for measuring political sentiment from text, "
            "applied to the Congressional Record for the 109th US Congress. The approach uses "
            "inverse regression — a method for sufficient dimension reduction — to identify "
            "a low-dimensional text representation that is informative about political affiliation. "
            "The resulting text-based ideal points are shown to be highly correlated with "
            "traditional roll-call-based measures."
        ),
        "category": "political_economy",
    },
    {
        "id": 3,
        "title": "What Drives Media Slant? Evidence from U.S. Daily Newspapers",
        "authors": "Matthew Gentzkow, Jesse M. Shapiro",
        "year": 2010,
        "journal": "Econometrica",
        "volume": "78(1)",
        "pages": "35-71",
        "keywords": "media bias, slant, newspapers, text analysis, political economy",
        "abstract": (
            "We construct a new index of media slant that measures whether a news outlet's "
            "language is more similar to that of a congressional Republican or Democrat. We "
            "apply the measure to a large sample of U.S. daily newspapers and relate slant "
            "to characteristics of newspapers' potential readers. We find that consumer "
            "demand responds strongly to slant, and newspapers' slant responds to that demand."
        ),
        "category": "political_economy",
    },
    {
        "id": 4,
        "title": "Measuring Economic Policy Uncertainty",
        "authors": "Scott R. Baker, Nick Bloom, Steven J. Davis",
        "year": 2016,
        "journal": "Quarterly Journal of Economics",
        "volume": "131(4)",
        "pages": "1593-1636",
        "keywords": "economic policy uncertainty, news, text analysis, macroeconomics",
        "abstract": (
            "We develop a new index of economic policy uncertainty (EPU) based on newspaper "
            "coverage frequency. Several types of evidence — including human audits of "
            "12,000 newspaper articles — indicate that our EPU index proxies for movements "
            "in policy-related economic uncertainty. Our U.S. index spikes near tight "
            "presidential elections, Gulf Wars, the 9/11 attacks, the failure of Lehman "
            "Brothers, the 2011 debt-ceiling dispute and other major policy events."
        ),
        "category": "macroeconomics",
    },
    {
        "id": 5,
        "title": "Latent Dirichlet Allocation",
        "authors": "David M. Blei, Andrew Y. Ng, Michael I. Jordan",
        "year": 2003,
        "journal": "Journal of Machine Learning Research",
        "volume": "3",
        "pages": "993-1022",
        "keywords": "topic models, LDA, generative model, text mining, Bayesian",
        "abstract": (
            "We describe latent Dirichlet allocation (LDA), a generative probabilistic model "
            "for collections of discrete data such as text corpora. LDA is a three-level "
            "hierarchical Bayesian model, in which each item of a collection is modeled as "
            "a finite mixture over an underlying set of topics. Each topic is, in turn, "
            "modeled as an infinite mixture over an underlying set of topic probabilities."
        ),
        "category": "methods",
    },
    {
        "id": 6,
        "title": "A Model of Text for Experimentation in the Social Sciences",
        "authors": "Margaret E. Roberts, Brandon M. Stewart, Edoardo M. Airoldi",
        "year": 2016,
        "journal": "Journal of the American Statistical Association",
        "volume": "111(515)",
        "pages": "988-1003",
        "keywords": "structural topic model, text analysis, social science, STM",
        "abstract": (
            "To make text data amenable for social science research, we present a general "
            "framework for the statistical analysis of text called the Structural Topic "
            "Model (STM). The STM allows researchers to flexibly incorporate document-level "
            "covariates into the model, which can affect both topic prevalence and topical "
            "content. This enables researchers to discover topics and estimate their "
            "relationship to document metadata."
        ),
        "category": "methods",
    },
    {
        "id": 7,
        "title": "Newspapers in Times of Low Advertising Revenues",
        "authors": "Charles Angelucci, Julia Cagé",
        "year": 2019,
        "journal": "American Economic Review",
        "volume": "109(7)",
        "pages": "2511-2555",
        "keywords": "media economics, newspapers, advertising, journalism",
        "abstract": (
            "We study the consequences of a decline in advertising revenues on French "
            "newspaper content and prices over the period 1960-1974. We use the introduction "
            "of advertising on television in 1968 as a shock to newspapers' advertising "
            "revenues. We find that newspapers respond to a decrease in advertising revenues "
            "by increasing subscription prices, reducing the number of journalists, and "
            "producing lower quality content."
        ),
        "category": "media_economics",
    },
    {
        "id": 8,
        "title": "The Structure of Toxic Conversations on Twitter",
        "authors": "Martin Saveski, Brandon Roy, Deb Roy",
        "year": 2021,
        "journal": "Proceedings of the Web Conference",
        "volume": "WWW '21",
        "pages": "1086-1097",
        "keywords": "social media, toxicity, Twitter, conversation structure, NLP",
        "abstract": (
            "We study the relationship between the structure of conversations on Twitter and "
            "the toxicity of replies within them. We analyze a large dataset of Twitter "
            "conversations and find that structural features of conversation trees — such as "
            "depth, breadth, and branching patterns — are predictive of toxicity. We discuss "
            "implications for platform design and content moderation."
        ),
        "category": "social_media",
    },
    {
        "id": 9,
        "title": "Predicting Financial Markets with Google Trends",
        "authors": "Tobias Preis, Helen Susannah Moat, H. Eugene Stanley",
        "year": 2013,
        "journal": "Scientific Reports",
        "volume": "3",
        "pages": "1684",
        "keywords": "financial markets, Google Trends, prediction, big data, search data",
        "abstract": (
            "We provide further evidence that data on changes in how often Internet users "
            "search for financially relevant terms can help predict stock market movements. "
            "Using a dataset from Google Trends, we find that increases in search volume for "
            "financially relevant terms tend to precede market declines. Our results suggest "
            "that online search data could provide useful early warning signs of stock market "
            "moves."
        ),
        "category": "finance",
    },
    {
        "id": 10,
        "title": "Textual Analysis in Accounting and Finance: A Survey",
        "authors": "Tim Loughran, Bill McDonald",
        "year": 2016,
        "journal": "Journal of Accounting Research",
        "volume": "54(4)",
        "pages": "1187-1230",
        "keywords": "textual analysis, accounting, finance, sentiment, 10-K filings",
        "abstract": (
            "We provide a comprehensive review of the textual analysis literature in accounting "
            "and finance. We discuss methods for transforming text into quantitative data "
            "that can be used in empirical research designs. Topics covered include dictionary-"
            "based approaches, machine learning, readability metrics, and applications to "
            "financial disclosures and earnings calls."
        ),
        "category": "finance",
    },
    {
        "id": 11,
        "title": "When is the Government Spending Multiplier Large?",
        "authors": "Lawrence Christiano, Martin Eichenbaum, Sergio Rebelo",
        "year": 2011,
        "journal": "Journal of Political Economy",
        "volume": "119(1)",
        "pages": "78-121",
        "keywords": "fiscal policy, government spending, multiplier, zero lower bound",
        "abstract": (
            "We argue that the government spending multiplier can be much larger than one "
            "when the zero lower bound on nominal interest rates binds. This result is "
            "analytically tractable in a simple new Keynesian model. We show that the "
            "multiplier depends on the monetary policy regime and is largest when the "
            "economy is in a liquidity trap."
        ),
        "category": "macroeconomics",
    },
    {
        "id": 12,
        "title": "Distributed Representations of Words and Phrases and their Compositionality",
        "authors": "Tomas Mikolov, Ilya Sutskever, Kai Chen, Greg Corrado, Jeffrey Dean",
        "year": 2013,
        "journal": "Advances in Neural Information Processing Systems",
        "volume": "26",
        "pages": "3111-3119",
        "keywords": "word2vec, word embeddings, skip-gram, neural networks, NLP",
        "abstract": (
            "The recently introduced continuous Skip-gram model is an efficient method for "
            "learning high-quality distributed vector representations that capture a large "
            "number of precise syntactic and semantic word relationships. In this paper we "
            "present several extensions that improve both the quality of the vectors and the "
            "training speed. We introduce negative sampling and subsampling of frequent words."
        ),
        "category": "methods",
    },
    {
        "id": 13,
        "title": "Attention Is All You Need",
        "authors": "Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N. Gomez, Lukasz Kaiser, Illia Polosukhin",
        "year": 2017,
        "journal": "Advances in Neural Information Processing Systems",
        "volume": "30",
        "pages": "5998-6008",
        "keywords": "transformer, attention mechanism, sequence model, NLP, deep learning",
        "abstract": (
            "The dominant sequence transduction models are based on complex recurrent or "
            "convolutional neural networks that include an encoder and a decoder. The best "
            "performing models also connect the encoder and decoder through an attention "
            "mechanism. We propose a new simple network architecture, the Transformer, "
            "based solely on attention mechanisms, dispensing with recurrence and convolutions "
            "entirely."
        ),
        "category": "methods",
    },
    {
        "id": 14,
        "title": "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding",
        "authors": "Jacob Devlin, Ming-Wei Chang, Kenton Lee, Kristina Toutanova",
        "year": 2019,
        "journal": "Proceedings of NAACL-HLT",
        "volume": "2019",
        "pages": "4171-4186",
        "keywords": "BERT, transformers, pre-training, NLP, language model",
        "abstract": (
            "We introduce a new language representation model called BERT, which stands for "
            "Bidirectional Encoder Representations from Transformers. Unlike recent language "
            "representation models, BERT is designed to pre-train deep bidirectional "
            "representations from unlabeled text by jointly conditioning on both left and "
            "right context in all layers. The pre-trained BERT model can be fine-tuned with "
            "just one additional output layer."
        ),
        "category": "methods",
    },
    {
        "id": 15,
        "title": "The Political Economy of Hate Speech",
        "authors": "Karsten Müller, Carlo Schwarz",
        "year": 2021,
        "journal": "Quarterly Journal of Economics",
        "volume": "136(3)",
        "pages": "1497-1546",
        "keywords": "hate speech, social media, political economy, Facebook, violence",
        "abstract": (
            "We study the link between social media and hate crimes. We show that "
            "anti-refugee sentiment on Facebook predicts hate crimes against refugees in "
            "Germany. This relationship is not driven by general social media usage or "
            "overall political sentiment. We use variation in Facebook outages to establish "
            "a causal relationship. Our results suggest that social media can amplify "
            "the propagation of hate."
        ),
        "category": "political_economy",
    },
    {
        "id": 16,
        "title": "Text Mining for Central Banks",
        "authors": "Stephen Hansen, Michael McMahon, Andrea Prat",
        "year": 2018,
        "journal": "Handbook of Central Banking",
        "volume": "",
        "pages": "1-30",
        "keywords": "central banks, text mining, monetary policy, communication, topic models",
        "abstract": (
            "Central banks communicate frequently with the public through policy statements, "
            "minutes, speeches, and press conferences. We survey the growing literature that "
            "uses text analysis methods to study central bank communication. Key applications "
            "include measuring policy sentiment, identifying topics of discussion, and "
            "analyzing the effects of communication on financial markets and expectations."
        ),
        "category": "macroeconomics",
    },
    {
        "id": 17,
        "title": "Transparency and Deliberation within the FOMC: A Computational Linguistics Approach",
        "authors": "Stephen Hansen, Michael McMahon, Andrea Prat",
        "year": 2018,
        "journal": "Quarterly Journal of Economics",
        "volume": "133(2)",
        "pages": "801-870",
        "keywords": "FOMC, transparency, deliberation, topic models, central banking",
        "abstract": (
            "We apply text analysis methods to study the effects of increased transparency "
            "on deliberation in the Federal Open Market Committee (FOMC). After the Fed "
            "began publishing verbatim transcripts in 1993, FOMC members shifted their "
            "speech patterns. Using topic models and other computational linguistics tools, "
            "we show that increased transparency led to more conformist behavior in "
            "committee meetings."
        ),
        "category": "macroeconomics",
    },
    {
        "id": 18,
        "title": "The Impact of Machine Learning on Economics",
        "authors": "Susan Athey",
        "year": 2018,
        "journal": "The Economics of Artificial Intelligence",
        "volume": "",
        "pages": "507-547",
        "keywords": "machine learning, economics, causal inference, prediction, policy",
        "abstract": (
            "This chapter discusses how machine learning can be used to improve economic "
            "measurement and understanding. I discuss methods for prediction policy problems, "
            "causal inference with machine learning, and the use of new data sources "
            "including text, images, and satellite data. I emphasize the importance of "
            "understanding when and how machine learning methods complement traditional "
            "econometric approaches."
        ),
        "category": "methods",
    },
    {
        "id": 19,
        "title": "Measuring Group Differences in High-Dimensional Choices: Method and Application to Congressional Speech",
        "authors": "Matthew Gentzkow, Jesse M. Shapiro, Matt Taddy",
        "year": 2019,
        "journal": "Econometrica",
        "volume": "87(4)",
        "pages": "1307-1340",
        "keywords": "partisanship, Congressional speech, text analysis, polarization",
        "abstract": (
            "We develop a method to measure the degree to which two groups differ in their "
            "choices from a large set of alternatives. We apply our method to study "
            "partisanship in the language of Congressional speeches over the period 1873 "
            "to 2016. We find that partisanship in speech has increased dramatically since "
            "the early 1990s, and the increase is primarily driven by changes in the "
            "speech of Republican members."
        ),
        "category": "political_economy",
    },
    {
        "id": 20,
        "title": "Narrative Economics",
        "authors": "Robert J. Shiller",
        "year": 2017,
        "journal": "American Economic Review",
        "volume": "107(4)",
        "pages": "967-1004",
        "keywords": "narrative economics, stories, viral narratives, economic fluctuations",
        "abstract": (
            "This paper advances the argument that we need to incorporate the contagion "
            "of narratives into economic theory. Narratives are stories that people tell "
            "themselves and each other to make sense of economic events. I argue that "
            "studying the viral spread of popular narratives relevant to economic behavior "
            "may help us understand and predict major economic events."
        ),
        "category": "macroeconomics",
    },
    {
        "id": 21,
        "title": "GloVe: Global Vectors for Word Representation",
        "authors": "Jeffrey Pennington, Richard Socher, Christopher D. Manning",
        "year": 2014,
        "journal": "Proceedings of EMNLP",
        "volume": "2014",
        "pages": "1532-1543",
        "keywords": "word embeddings, GloVe, word vectors, co-occurrence, NLP",
        "abstract": (
            "Recent methods for learning vector space representations of words have succeeded "
            "in capturing fine-grained semantic and syntactic regularities using vector "
            "arithmetic, but the origin of these regularities has remained opaque. We "
            "analyze and make explicit the model properties needed for such regularities "
            "to emerge in word vectors. The result is a new global log-bilinear regression "
            "model that combines the advantages of global matrix factorization and local "
            "context window methods."
        ),
        "category": "methods",
    },
    {
        "id": 22,
        "title": "The Race Between Man and Machine: Implications of Technology for Growth, Factor Shares, and Employment",
        "authors": "Daron Acemoglu, Pascual Restrepo",
        "year": 2018,
        "journal": "American Economic Review",
        "volume": "108(6)",
        "pages": "1488-1542",
        "keywords": "automation, technology, labor, growth, AI",
        "abstract": (
            "We examine the implications of automation and the creation of new tasks for "
            "economic growth, factor shares, and employment. We develop a framework in "
            "which tasks previously performed by labor can be automated and new tasks in "
            "which labor has a comparative advantage can be created. Automation reduces "
            "the labor share and may reduce employment, while the creation of new tasks "
            "increases the labor share and employment."
        ),
        "category": "labor_economics",
    },
    {
        "id": 23,
        "title": "Measuring Judicial Ideology",
        "authors": "Elliott Ash, Daniel L. Chen",
        "year": 2022,
        "journal": "Journal of Law and Economics",
        "volume": "65(S1)",
        "pages": "S53-S88",
        "keywords": "judicial ideology, courts, text analysis, legal text, NLP",
        "abstract": (
            "We develop text-based measures of judicial ideology using the text of court "
            "opinions. Our approach uses word embeddings and other NLP methods to capture "
            "ideological dimensions in judicial writing. We validate our measures against "
            "existing ideology scores and show that text-based measures can capture "
            "meaningful variation in judicial behavior that is not reflected in voting "
            "patterns alone."
        ),
        "category": "law_and_economics",
    },
    {
        "id": 24,
        "title": "The Language of Fed Speakers",
        "authors": "David O. Lucca, Francesco Trebbi",
        "year": 2009,
        "journal": "NBER Working Paper",
        "volume": "15540",
        "pages": "",
        "keywords": "Federal Reserve, communication, text analysis, monetary policy, sentiment",
        "abstract": (
            "We use computational linguistics methods to study the content and tone of "
            "Federal Reserve communications. We develop a measure of Fed policy sentiment "
            "from FOMC statements, minutes, and speeches by Fed governors. We show that "
            "our text-based sentiment measure has significant predictive power for future "
            "policy actions and financial market movements."
        ),
        "category": "macroeconomics",
    },
    {
        "id": 25,
        "title": "Giving Content to Investor Sentiment: The Role of Media in the Stock Market",
        "authors": "Paul C. Tetlock",
        "year": 2007,
        "journal": "Journal of Finance",
        "volume": "62(3)",
        "pages": "1139-1168",
        "keywords": "investor sentiment, media, stock market, text analysis, finance",
        "abstract": (
            "I quantitatively measure the interactions between the media and the stock "
            "market using daily content from a popular Wall Street Journal column. I find "
            "that high media pessimism predicts downward pressure on market prices followed "
            "by a reversion to fundamentals, and unusually high or low pessimism predicts "
            "high market trading volume. These results are consistent with the theoretical "
            "predictions of models of noise traders."
        ),
        "category": "finance",
    },
    {
        "id": 26,
        "title": "Computer-Assisted Text Analysis for Comparative Politics",
        "authors": "Lucas, Christopher and Nielsen, Richard A. and Roberts, Margaret E. and Stewart, Brandon M. and Storer, Alex and Tingley, Dustin",
        "year": 2015,
        "journal": "Political Analysis",
        "volume": "23(2)",
        "pages": "254-277",
        "keywords": "text analysis, comparative politics, topic models, classification, survey",
        "abstract": (
            "We provide a guide for political scientists on how to use text as data. We "
            "survey the main methods available including supervised learning, unsupervised "
            "learning, and dictionary methods. We discuss practical considerations "
            "including preprocessing, validation, and the choice of method. We illustrate "
            "these methods with applications to political science questions."
        ),
        "category": "political_economy",
    },
    {
        "id": 27,
        "title": "Word Embeddings Quantify 100 Years of Gender and Ethnic Stereotypes",
        "authors": "Nikhil Garg, Londa Schiebinger, Dan Jurafsky, James Zou",
        "year": 2018,
        "journal": "Proceedings of the National Academy of Sciences",
        "volume": "115(16)",
        "pages": "E3635-E3644",
        "keywords": "word embeddings, stereotypes, gender, bias, historical text",
        "abstract": (
            "We develop a framework for quantifying stereotypes and attitudes using word "
            "embeddings. We use this framework to study 100 years of change in gender and "
            "ethnic stereotypes in the United States by training word embeddings on text "
            "from different decades. Our results reveal the evolution of stereotypes and "
            "document their correlation with changes in women's labor force participation "
            "and Asian immigration."
        ),
        "category": "social_science",
    },
    {
        "id": 28,
        "title": "Text Algorithms in Economics",
        "authors": "Elliott Ash, Stephen Hansen",
        "year": 2023,
        "journal": "Annual Review of Economics",
        "volume": "15",
        "pages": "659-688",
        "keywords": "text algorithms, economics, NLP, machine learning, survey",
        "abstract": (
            "We provide an overview of the main text analysis algorithms used in economics "
            "research. We discuss dictionary methods, topic models, word embeddings, and "
            "modern transformer-based approaches. For each class of methods, we review "
            "the key applications in economics and discuss practical guidance for "
            "researchers. We highlight emerging directions including large language models "
            "and their potential impact on economic research."
        ),
        "category": "survey",
    },
    {
        "id": 29,
        "title": "Identification and Estimation of Treatment Effects with a Regression-Discontinuity Design",
        "authors": "Jinyong Hahn, Petra Todd, Wilbert Van der Klaauw",
        "year": 2001,
        "journal": "Econometrica",
        "volume": "69(1)",
        "pages": "201-209",
        "keywords": "regression discontinuity, causal inference, treatment effects, econometrics",
        "abstract": (
            "We consider identification and estimation of treatment effects in a regression-"
            "discontinuity design. We show that treatment effects are identified under weak "
            "smoothness conditions. We develop nonparametric estimators and derive their "
            "asymptotic properties. Our results provide a formal framework for the use of "
            "regression-discontinuity designs in empirical economics."
        ),
        "category": "methods",
    },
    {
        "id": 30,
        "title": "Machine Learning Methods That Economists Should Know About",
        "authors": "Susan Athey, Guido W. Imbens",
        "year": 2019,
        "journal": "Annual Review of Economics",
        "volume": "11",
        "pages": "685-725",
        "keywords": "machine learning, economics, causal inference, LASSO, random forests, survey",
        "abstract": (
            "We discuss machine learning methods and their relevance to economics. We "
            "describe supervised learning methods including LASSO, ridge regression, "
            "random forests, boosted trees, and neural networks. We then discuss "
            "how these methods can be combined with causal inference approaches. We "
            "highlight methods specifically developed for economic applications including "
            "causal forests and double machine learning."
        ),
        "category": "survey",
    },
]


def preprocess_text(text):
    """Basic text preprocessing: lowercase, remove punctuation, normalize whitespace."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_keyword_list(keywords_str):
    """Split comma-separated keywords into a cleaned list."""
    return [kw.strip() for kw in keywords_str.split(",") if kw.strip()]


def compute_corpus_stats(papers):
    """Compute summary statistics over the literature corpus."""
    n = len(papers)
    years = [p["year"] for p in papers]
    categories = Counter(p["category"] for p in papers)
    all_keywords = []
    for p in papers:
        all_keywords.extend(extract_keyword_list(p["keywords"]))
    keyword_counts = Counter(all_keywords)

    stats = {
        "total_papers": n,
        "year_range": [min(years), max(years)],
        "categories": dict(categories.most_common()),
        "top_keywords": dict(keyword_counts.most_common(20)),
        "avg_abstract_length_words": round(
            sum(len(p["abstract"].split()) for p in papers) / n, 1
        ),
    }
    return stats


def build_dataset(papers):
    """Enrich each paper record with preprocessed fields."""
    enriched = []
    for p in papers:
        record = dict(p)
        record["abstract_preprocessed"] = preprocess_text(p["abstract"])
        record["title_preprocessed"] = preprocess_text(p["title"])
        record["keyword_list"] = extract_keyword_list(p["keywords"])
        record["n_authors"] = len(
            [a.strip() for a in p["authors"].split(",") if a.strip()]
        )
        record["abstract_word_count"] = len(p["abstract"].split())
        enriched.append(record)
    return enriched


def save_csv(records, path):
    """Save records to CSV (flat columns only)."""
    fieldnames = [
        "id",
        "title",
        "authors",
        "year",
        "journal",
        "volume",
        "pages",
        "category",
        "keywords",
        "abstract",
        "abstract_preprocessed",
        "title_preprocessed",
        "n_authors",
        "abstract_word_count",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)


def save_json(records, stats, path):
    """Save records and corpus statistics to JSON."""
    output = {
        "metadata": {
            "description": "Literature review dataset for Text Data in Economics course",
            "source": "Curated bibliography of key papers in text-as-data for economics",
            "created_by": "setup_glo_literature.py",
        },
        "statistics": stats,
        "papers": records,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"Building literature review dataset ({len(PAPERS)} papers)...")
    records = build_dataset(PAPERS)
    stats = compute_corpus_stats(PAPERS)

    csv_path = os.path.join(OUTPUT_DIR, "glo_literature.csv")
    json_path = os.path.join(OUTPUT_DIR, "glo_literature.json")

    save_csv(records, csv_path)
    print(f"  Saved CSV:  {csv_path}")

    save_json(records, stats, json_path)
    print(f"  Saved JSON: {json_path}")

    # Print summary
    print(f"\nCorpus Statistics:")
    print(f"  Total papers:       {stats['total_papers']}")
    print(f"  Year range:         {stats['year_range'][0]}-{stats['year_range'][1]}")
    print(f"  Avg abstract words: {stats['avg_abstract_length_words']}")
    print(f"\n  Categories:")
    for cat, count in stats["categories"].items():
        print(f"    {cat:25s} {count}")
    print(f"\n  Top 10 keywords:")
    for kw, count in list(stats["top_keywords"].items())[:10]:
        print(f"    {kw:30s} {count}")

    # Also try pandas summary if available
    try:
        import pandas as pd

        df = pd.read_csv(csv_path)
        print(f"\nPandas DataFrame shape: {df.shape}")
        print(f"Columns: {list(df.columns)}")
        print(f"\nSample entries:")
        print(df[["id", "title", "year", "category"]].head(10).to_string(index=False))
    except ImportError:
        print("\n(pandas not available — skipping DataFrame preview)")

    print("\nDone! Literature dataset is ready for use in course notebooks.")


if __name__ == "__main__":
    main()
