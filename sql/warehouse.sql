CREATE TABLE features(
 run TEXT NOT NULL, bearing TEXT NOT NULL, time TEXT NOT NULL, source_ordinal INTEGER NOT NULL CHECK(source_ordinal>0),
 samples INTEGER NOT NULL CHECK(samples=20480), rms REAL NOT NULL CHECK(rms>0), crest REAL NOT NULL CHECK(crest>=1),
 kurtosis REAL NOT NULL CHECK(kurtosis>=1),mid_fraction REAL NOT NULL CHECK(mid_fraction BETWEEN 0 AND 1),
 high_fraction REAL NOT NULL CHECK(high_fraction BETWEEN 0 AND 1), PRIMARY KEY(run,bearing,time)
) STRICT;
