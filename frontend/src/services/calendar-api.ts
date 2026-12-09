/**
 * Calendar REST API client methods.
 */

import { request } from "@/services/http-client";
import type { CalendarData } from "@/types/planx";

export const calendarApi = {
  /**
   * Fetch Calendar scheduled items, daily occurrences, unscheduled items, and day comment counts.
   *
   * @param projectId Target Project UUID.
   * @param startDate Inclusive ISO YYYY-MM-DD range start.
   * @param endDate Inclusive ISO YYYY-MM-DD range end.
   * @returns CalendarData payload.
   */
  getCalendar: (
    projectId: string,
    startDate: string,
    endDate: string
  ): Promise<CalendarData> =>
    request<CalendarData>(
      `/api/v1/projects/${projectId}/calendar?start_date=${startDate}&end_date=${endDate}`
    ),
};
