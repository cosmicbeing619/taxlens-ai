"use client";

import type { ReactNode } from "react";
import type { FilingStatus } from "@/lib/api";
import { FILING_STATUS_OPTIONS, YEAR_MODE_OPTIONS, type YearMode } from "@/lib/labels";
import { UploadDropzone } from "./upload-dropzone";
import { YearStatusControl } from "./year-status-control";

export interface NavbarProps {
  yearMode: YearMode;
  onYearModeChange: (mode: YearMode) => void;
  filingStatus: FilingStatus;
  onFilingStatusChange: (status: FilingStatus) => void;
  onUploadFile: (file: File) => void;
  onUploadRejected: (message: string) => void;
  uploading?: boolean;
  /** The upload result or refusal, shown beside the buttons. */
  notice?: ReactNode;
}

/** Brand, year/status segments and the document actions. */
export function Navbar({
  yearMode,
  onYearModeChange,
  filingStatus,
  onFilingStatusChange,
  onUploadFile,
  onUploadRejected,
  uploading = false,
  notice,
}: NavbarProps) {
  return (
    <header className="navbar">
      <div className="brand">
        <div className="logo" aria-hidden="true">
          TL
        </div>
        <div className="brand-name">
          TaxLens <span>AI</span>
        </div>
        <span className="pill">v1.0 Fintech Workspace</span>
      </div>

      <span className="nav-label" aria-hidden="true">
        Tax year
      </span>
      <YearStatusControl
        label="Tax year"
        options={YEAR_MODE_OPTIONS}
        value={yearMode}
        onChange={onYearModeChange}
      />

      <span className="nav-label" aria-hidden="true">
        Filing status
      </span>
      <YearStatusControl
        label="Filing status"
        options={FILING_STATUS_OPTIONS}
        value={filingStatus}
        onChange={onFilingStatusChange}
      />

      <div className="nav-actions">
        {notice}
        <UploadDropzone onUpload={onUploadFile} onReject={onUploadRejected} disabled={uploading} />
      </div>
    </header>
  );
}
