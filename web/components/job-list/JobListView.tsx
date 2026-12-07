"use client";

import { useMemo } from "react";
import type { JobListItem } from "@/lib/listing";
import { lastCollectedAt, pageCount, pageOf } from "@/lib/listing";
import type { ListQuery } from "@/lib/filters";
import {
  applyQuery,
  isFiltered,
  languageCounts,
  parseQuery,
  roleCounts,
  toSearch,
} from "@/lib/filters";
import { setUrlSearch, useUrlSearch } from "@/lib/url-search";
import { JobFilters } from "./JobFilters";
import { JobList } from "./JobList";
import { JobListHeader } from "./JobListHeader";
import { JobSort } from "./JobSort";
import { Pagination } from "./Pagination";

/**
 * The list screen. Filters, sort and page live in the query string;
 * the page is prerendered for an empty one and filtered in the browser.
 */
export function JobListView({ jobs }: { jobs: JobListItem[] }) {
  const search = useUrlSearch();
  const query = useMemo(() => parseQuery(search), [search]);
  const found = useMemo(() => applyQuery(jobs, query), [jobs, query]);
  const facets = useMemo(
    () => ({
      roles: roleCounts(jobs),
      languages: languageCounts(jobs),
      lastCollected: lastCollectedAt(jobs),
    }),
    [jobs],
  );

  const pages = pageCount(found.length);
  const page = Math.min(query.page, pages);

  /** A new filter or sort starts again from the first page. */
  const change = (next: ListQuery) =>
    setUrlSearch(toSearch({ ...next, page: 1 }), "replace");
  const turn = (to: number) => {
    setUrlSearch(toSearch({ ...query, page: to }), "push");
    window.scrollTo({ top: 0 });
  };

  return (
    <>
      <JobListHeader lastCollected={facets.lastCollected} />
      <div className="mx-auto flex max-w-280 flex-wrap items-start gap-10 px-6 pb-16">
        <JobFilters
          query={query}
          onChange={change}
          roles={facets.roles}
          languages={facets.languages}
          total={jobs.length}
        />
        <div className="flex min-w-0 flex-[999_1_560px] flex-col">
          <JobList
            jobs={pageOf(found, page)}
            found={found.length}
            total={jobs.length}
            filtered={isFiltered(query)}
            lastCollected={facets.lastCollected}
            sort={
              <JobSort
                sort={query.sort}
                onChange={(sort) => change({ ...query, sort })}
              />
            }
          />
          <Pagination
            page={page}
            pages={pages}
            hrefOf={(to) => `/jobs/${toSearch({ ...query, page: to })}`}
            onTurn={turn}
          />
        </div>
      </div>
    </>
  );
}
