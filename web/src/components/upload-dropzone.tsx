"use client";

import { useRef, type ChangeEvent } from "react";
import { MAX_UPLOAD_BYTES } from "@/lib/constants";
import { Button } from "./ui/button";

export interface UploadDropzoneProps {
  accept?: string;
  maxBytes?: number;
  onUpload: (file: File) => void;
  /** A client-side refusal (wrong size); the server remains authoritative. */
  onReject: (message: string) => void;
  disabled?: boolean;
}

/**
 * The "+ Upload PDF" control and its file input.
 *
 * The visible control is a real <button>, so it is reachable and operable by
 * keyboard and assistive technology (FR3.1); activating it clicks the file
 * input, which is visually hidden with sr-only, never display:none. Both
 * controls are natively disabled while an upload is in flight.
 */
export function UploadDropzone({
  accept = "application/pdf,.pdf",
  maxBytes = MAX_UPLOAD_BYTES,
  onUpload,
  onReject,
  disabled = false,
}: UploadDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  function handleChange(event: ChangeEvent<HTMLInputElement>): void {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) {
      return;
    }
    if (file.size > maxBytes) {
      onReject(
        `"${file.name}" is larger than ${Math.round(maxBytes / (1024 * 1024))} MB; choose a smaller PDF.`,
      );
      return;
    }
    onUpload(file);
  }

  return (
    <>
      <Button
        variant="primary"
        onClick={() => inputRef.current?.click()}
        disabled={disabled}
        data-testid="upload-button"
      >
        + Upload PDF
      </Button>
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="sr-only"
        tabIndex={-1}
        disabled={disabled}
        aria-label="Upload a PDF document"
        onChange={handleChange}
        data-testid="upload-input"
      />
    </>
  );
}
