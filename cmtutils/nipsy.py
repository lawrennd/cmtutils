# Utility functions for processing NIPS reviews.
import datetime as dt
import pandas as pd
import numpy as np
import requests
import gzip
import json
import os

from cmtutils.config import *

# Date of different review events.
events = {}
# Time stamps from CMT are on separate time? If so add here
offset = dt.timedelta(hours=0)
events['reviews'] = dt.datetime(2014, 7, 21, 23, 59) + offset
events['rebuttal_start'] = dt.datetime(2014, 8, 3, 23, 59) + offset
events['rebuttal_ends'] = dt.datetime(2014, 8, 11, 23, 59) + offset
events['start_teleconference'] = dt.datetime(2014, 8, 19, 23, 59) +offset
events['decisions_despatched'] = dt.datetime(2014, 9, 5, 23, 59) + offset

# Date range across which we have review information.
review_date_range = pd.date_range('2014/07/01', periods=72, freq='D')
review_store = os.path.expandvars(config.get('review data', 'directory'))
review_file = os.path.expandvars(config.get('review data', 'file'))
final_decisions_file = os.path.expandvars(config.get('review data', 'final_decisions'))
outlet_name_mapping = os.path.expandvars(config.get('review data', 'outlet_name_mapping'))

def load_semantic_ids():
    """Load in the semantic scholar ids."""
    id = pd.read_excel(os.path.join(review_store,
                                    final_decisions_file), 
                       sheet_name="Semantic Impact", 
                       converters={"ID" : int})
    return id.set_index(id['ID'].apply(str))

def load_decisions():
    """Load in the final decisions ids."""
    decisions = pd.read_excel(os.path.join(review_store,
                                    final_decisions_file), 
                       sheet_name="Final Decisions", 
                       converters={"index" : int})
    # Remove rows with NaN as index (caused by count checks at bottome of sheet).
    decisions = decisions.loc[decisions.index.dropna()]
    return decisions.set_index(decisions['index'].apply(str))

# Layout of the review store for derived data (CIP-0004). Citation snapshots
# are one file per date in a subdirectory; the older layout kept pickles
# alongside everything else, and is still read when no Parquet file exists.
citations_dir = 'semantic-scholar-cites'
raw_responses_dir = 'semantic-scholar-raw'
_legacy_citation_suffix = '-semantic-scholar-cites.pickle'


def _read_parquet(path):
    try:
        return pd.read_parquet(path)
    except ImportError as err:
        raise ImportError(
            "Reading " + path + " needs pyarrow. Install it with: pip install pyarrow"
        ) from err


def _write_parquet(df, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        df.to_parquet(path)
    except ImportError as err:
        raise ImportError(
            "Writing " + path + " needs pyarrow. Install it with: pip install pyarrow"
        ) from err


def _citation_paths(date):
    """The Parquet path and the legacy pickle path for a citation snapshot."""
    return (os.path.join(review_store, citations_dir, date + '.parquet'),
            os.path.join(review_store, date + _legacy_citation_suffix))


def citation_dates():
    """List the dates of the citation snapshots available in the review store, oldest first."""
    dates = set()
    parquet_dir = os.path.join(review_store, citations_dir)
    if os.path.isdir(parquet_dir):
        dates.update(f[:-len('.parquet')] for f in os.listdir(parquet_dir)
                     if f.endswith('.parquet'))
    if os.path.isdir(review_store):
        dates.update(f[:-len(_legacy_citation_suffix)] for f in os.listdir(review_store)
                     if f.endswith(_legacy_citation_suffix))
    return sorted(dates)


def load_citation_counts(date="2021-06-11"):
    """Load in the semantic scholar citation counts stored in a given date.

    Reads ``semantic-scholar-cites/<date>.parquet`` in the review store if it
    exists, otherwise the older ``<date>-semantic-scholar-cites.pickle``.
    """
    parquet_path, pickle_path = _citation_paths(date)
    if os.path.exists(parquet_path):
        return _read_parquet(parquet_path)
    if os.path.exists(pickle_path):
        return pd.read_pickle(pickle_path)
    raise FileNotFoundError(
        "No citation counts for " + date + ". Looked for " + parquet_path
        + " and " + pickle_path + ". Available dates: "
        + (", ".join(citation_dates()) or "none") + "."
    )


def save_citation_counts(citations, date):
    """Save a citation counts data frame for a date, in Parquet, in the review store."""
    path = _citation_paths(date)[0]
    _write_parquet(citations, path)
    return path


def _raw_path(date):
    return os.path.join(review_store, raw_responses_dir, date + '.json.gz')


def save_raw_responses(responses, date):
    """Save the raw Semantic Scholar responses (a dictionary keyed by paper) as gzipped JSON."""
    path = _raw_path(date)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path, 'wt', encoding='utf-8') as f:
        json.dump(responses, f)
    return path


def load_raw_responses(date):
    """Load the raw Semantic Scholar responses saved for a date."""
    path = _raw_path(date)
    if not os.path.exists(path):
        raise FileNotFoundError("No raw Semantic Scholar responses for " + date
                                + ". Looked for " + path + ".")
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return json.load(f)

def augment_decisions(decisions):
    """Add some useful column to the decisions data frame."""
    def avg_vals(vals):
        if type(vals) is not str:
            return np.nan

        lvals = vals.split(",")
        return np.mean([float(val) for val in lvals])
    col_list = ['quality', 'impact', 'calibrated_quality', 'confidence']
    for col in col_list:
        decisions['average_' + col] = decisions[col].apply(avg_vals)
    decisions['accept'] = ((decisions.Status=="Poster") | (decisions.Status=="Spotlight") | (decisions.Status=="Oral"))
    decisions['reject'] = (decisions.Status=="Reject")
    decisions['all'] = pd.Series(data=True, index=decisions.index)
        
def join_decisions_citations(decisions, citations):
    joindf = decisions.join(citations, )
    # Set papers with no venue but with ArXiv ID as having ArXiv venue
    joindf.loc[(joindf.venue=='') & (~pd.isna(joindf.arxivId)),'venue'] = "ArXiv"
    joindf.loc[(joindf.venue==''),'venue'] = "None"
    joindf['reject_not_arxiv'] = ((joindf.Status=="Reject") & (joindf.venue != "ArXiv") & (joindf.venue != "None"))
    joindf['reject_arxiv'] = ((joindf.Status=="Reject") & (joindf.venue == "ArXiv"))
    joindf['published'] = ((joindf.accept) | (joindf.reject_not_arxiv))
    return joindf

def get_scholar(url, timeout):
    """Get paper information from semantic scholar"""
    r = requests.get(url, timeout=timeout)

    if r.status_code == 200:
        data = r.json()
        if len(data) == 1 and 'error' in data:
            data = {}
        return data
    elif r.status_code == 429:
        raise requests.exceptions.ConnectionRefusedError('HTTP status 429 Too Many Requests.')

def download_citation_counts(citations_dict = None, semantic_ids = None, timeout=20):
    """Download citation counts from semantic scholar."""
    key_missing = []
    if citations_dict is None:
        citations_dict = {}

    if semantic_ids is None:
        semantic_ids = load_semantic_ids()
        
    paper_semantic = {}
    for index, s2crid in semantic_ids['S2CRID'].items():
        if s2crid != "?" and not np.isnan(s2crid):
            paper_semantic[str(index)] = str(s2crid)        

    for key in paper_semantic:
        if key not in citations_dict or citations_dict[key] == {} or citations_dict[key] is None:
            try:
                citations_dict[key] = get_scholar('https://api.semanticscholar.org/v1/paper/CorpusID:'+paper_semantic[key].strip(), timeout=timeout)
                if citations_dict[key] != {} and citations_dict[key] is not None:
                    print("Added key ", key, " of ID ", paper_semantic[key])
                else:
                    print("Failed to add ", key, " of ID ", paper_semantic[key])
                    key_missing.append(key)
            except requests.exceptions.ReadTimeout as e:
                key_missing.append(key)
                print("Read time out for key ", key)

    for key in paper_semantic:
        if key in citations_dict:
            if citations_dict[key] == {} or citations_dict[key] is None:
                del citations_dict[key]
    return citations_dict
        

        
def load_review_history():
    """Load in the history of the NIPS reviews.

    Reads the Parquet version of ``review_file`` (the same name with a
    ``.parquet`` extension) if it exists, otherwise the pickle named in the
    configuration.
    """
    pickle_path = os.path.join(review_store, review_file)
    parquet_path = os.path.splitext(pickle_path)[0] + '.parquet'
    if os.path.exists(parquet_path):
        return _read_parquet(parquet_path)
    if os.path.exists(pickle_path):
        return pd.read_pickle(pickle_path)
    raise FileNotFoundError(
        "No review history. Looked for " + parquet_path + " and " + pickle_path
        + ". The file name comes from 'file' in the [review data] section of ~/.cmt_user.cfg."
    )

def reviews_before(reviews, date):
    "Give a review snapshot of reviews before a certain date."
    indices = (((reviews.LastUpdated<=date) & (reviews.LastSeen>date))
               | ((reviews.LastUpdated<=date) & (reviews.LastSeen.isnull())))
    return reviews[indices].sort_values(by='LastUpdated').drop_duplicates(subset=['Email', 'ID'], keep='last')

def reviews_status(reviews, datetime, column=None):
    """Give a snapshot of the reviews at any given time. Use multi-index across ID
    and Email"""

    if column is not None:
        return reviews_before(reviews, datetime).set_index(['ID', 'Email'])[column].sort_index()
    else:
        return reviews_before(reviews, datetime).set_index(['ID', 'Email']).sort_index()





def late_early_values(reviews, column):
    "Compute a statistic for late reviews and a statistic for early reviews"
    first_entered = reviews.sort_values(by='LastUpdated', ascending=False).drop_duplicates(subset=['ID', 'Email'],keep='last').sort_values(by='LastUpdated')
    cat1 = first_entered[column][first_entered.LastUpdated<events['reviews']]
    cat2 = first_entered[column][(first_entered.LastUpdated>events['reviews'])& (first_entered.LastUpdated < events['rebuttal_start'])]

    return cat1, cat2


# def top_papers(reviews):
#     """Compute the top review levels."""
#     for date in review_date_range:
        
