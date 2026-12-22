-- One table for each summary file made by spark/analyze.py.
-- include_bots: true = people and bots, false = people only.
-- top_repos.users: different users who did more than give the repo a star.

CREATE TABLE IF NOT EXISTS language_by_month (
    month        date          NOT NULL,
    include_bots boolean       NOT NULL,
    language     text          NOT NULL,
    opened_prs   integer       NOT NULL,
    share_pct    numeric(7, 4) NOT NULL,
    PRIMARY KEY (month, include_bots, language)
);

CREATE TABLE IF NOT EXISTS language_growth (
    include_bots    boolean        NOT NULL,
    language        text           NOT NULL,
    early_prs       integer        NOT NULL,
    late_prs        integer        NOT NULL,
    early_share_pct numeric(7, 4)  NOT NULL,
    late_share_pct  numeric(7, 4)  NOT NULL,
    change_points   numeric(7, 4)  NOT NULL,
    growth_pct      numeric(12, 2) NOT NULL,
    is_small        boolean        NOT NULL, -- few pull requests, so the change may be chance
    PRIMARY KEY (include_bots, language)
);

CREATE TABLE IF NOT EXISTS top_repos (
    include_bots boolean NOT NULL,
    ranked_by    text    NOT NULL,
    rank         integer NOT NULL,
    repo_id      bigint  NOT NULL,
    repo_name    text    NOT NULL,
    events       integer NOT NULL,
    opened_prs   integer NOT NULL,
    users        integer NOT NULL,
    PRIMARY KEY (include_bots, ranked_by, rank)
);

CREATE TABLE IF NOT EXISTS event_types_by_month (
    month        date          NOT NULL,
    include_bots boolean       NOT NULL,
    event_type   text          NOT NULL,
    events       integer       NOT NULL,
    share_pct    numeric(7, 4) NOT NULL,
    PRIMARY KEY (month, include_bots, event_type)
);

CREATE TABLE IF NOT EXISTS bots_vs_humans (
    month                date          NOT NULL,
    actor_type           text          NOT NULL,
    events               integer       NOT NULL,
    opened_prs           integer       NOT NULL,
    events_share_pct     numeric(7, 4) NOT NULL,
    opened_prs_share_pct numeric(7, 4) NOT NULL,
    PRIMARY KEY (month, actor_type)
);
