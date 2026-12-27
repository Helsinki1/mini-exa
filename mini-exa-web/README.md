# mini-exa-web

Build one interface for exploring papers, checking sources and saving research. The browser talks only to [search-api](../search-api/). It has no database, scheduler, model or storage credentials.

| Screen | Send | Render |
| --- | --- | --- |
| Search & Contents | `POST /search` with a query or metadata filters, then `POST /contents` with a selected `version_id` | Ranked hits and the cited passage, table or figure at its saved location |
| Answer & Agent | `POST /answer` with `question` or `POST /agent/runs` with `objective`, then `GET /agent/runs/{run_id}` | Answer with sources, insufficient evidence, or run progress and a cited report |
| Websets | `POST /websets` with `criteria` and `columns`, then `GET /websets/{webset_id}` | Saved rows and the evidence for each verified value |

Keep run and set IDs in the URL so a reload resumes polling. Stop on success or failure. Open citations by version and chunk, even after the source changes. Distinguish an empty result, a missing source and a failed request.
