/**
 * Media image upload REST API client methods.
 */

import { getApiBaseUrl, parseErrorResponse } from "@/services/http-client";
import type { MediaAsset } from "@/types/planx";

export const mediaApi = {
  /**
   * Upload an image file to a Project for Markdown embedding.
   *
   * @param projectId Owning Project UUID.
   * @param file Browser File object to upload.
   * @returns Uploaded MediaAsset metadata including URL and Markdown snippet.
   */
  uploadImage: async (projectId: string, file: File): Promise<MediaAsset> => {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch(
      `${getApiBaseUrl()}/api/v1/projects/${projectId}/uploads/images`,
      {
        method: "POST",
        credentials: "include",
        body: formData,
      }
    );
    if (!res.ok) {
      throw await parseErrorResponse(res, "Image upload failed", "UPLOAD_ERROR");
    }
    return (await res.json()) as MediaAsset;
  },
};
