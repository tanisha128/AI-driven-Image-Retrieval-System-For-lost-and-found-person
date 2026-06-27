import { useState, useCallback } from 'react';
import { Upload, CheckCircle, XCircle, Loader2 } from 'lucide-react';

interface UploadZoneProps {
  onFileSelect: (file: File) => void;
  status?: 'idle' | 'validating' | 'success' | 'error';
  message?: string;
  preview?: string;
  faceDetected?: boolean;
  confidence?: number;
}

export default function UploadZone({
  onFileSelect,
  status = 'idle',
  message,
  preview,
  faceDetected,
  confidence
}: UploadZoneProps) {
  const [dragActive, setDragActive] = useState(false);

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      onFileSelect(e.dataTransfer.files[0]);
    }
  }, [onFileSelect]);

  const handleChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      onFileSelect(e.target.files[0]);
    }
  }, [onFileSelect]);

  return (
    <div className="w-full">
      <div
        className={`relative border-2 border-dashed rounded-lg p-12 transition-all duration-200 ${
          dragActive
            ? 'border-[#3B82F6] bg-[#3B82F6]/10'
            : status === 'success'
            ? 'border-[#10B981] bg-[#10B981]/5'
            : status === 'error'
            ? 'border-[#EF4444] bg-[#EF4444]/5'
            : 'border-[#2A3A5C] bg-[#1C2539]'
        }`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        <input
          type="file"
          id="file-upload"
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
          accept="image/*"
          onChange={handleChange}
        />

        <div className="text-center">
          {preview ? (
            <div className="mb-4">
              <div className="relative inline-block">
                <img
                  src={preview}
                  alt="Upload preview"
                  className="max-w-md max-h-64 rounded-lg"
                />
                {faceDetected && (
                  <div className="absolute inset-8 border-4 border-[#10B981] rounded-lg pointer-events-none" />
                )}
              </div>
            </div>
          ) : (
            <div className="mb-4">
              {status === 'validating' ? (
                <Loader2 className="w-16 h-16 text-[#3B82F6] mx-auto animate-spin" />
              ) : status === 'success' ? (
                <CheckCircle className="w-16 h-16 text-[#10B981] mx-auto" />
              ) : status === 'error' ? (
                <XCircle className="w-16 h-16 text-[#EF4444] mx-auto" />
              ) : (
                <Upload className="w-16 h-16 text-[#9CA3AF] mx-auto" />
              )}
            </div>
          )}

          <div className="text-lg text-white mb-2">
            {status === 'validating'
              ? 'Validating image...'
              : status === 'success'
              ? `Face detected (confidence ${confidence}%)`
              : status === 'error'
              ? 'No face found — please upload a clearer photo'
              : 'Drag and drop photo here, or click to browse'}
          </div>

          {message && (
            <div className="text-sm text-[#9CA3AF]">{message}</div>
          )}

          {status === 'idle' && (
            <div className="text-sm text-[#4B5563] mt-2">
              Supported formats: JPG, PNG, JPEG (max 10MB)
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
