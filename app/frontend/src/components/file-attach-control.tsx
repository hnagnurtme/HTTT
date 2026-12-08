import { useRef, useState } from 'react';
import { Close, Document, Upload } from '@carbon/icons-react';
import { doctypeApi, extractFrappeError } from '@/api/doctype.api';
import { notify } from '@/lib/notify';
import { Button, IconButton } from '@/shared/ui';

const IMAGE_EXT_RE = /\.(png|jpe?g|gif|webp|bmp|svg)(\?.*)?$/i;

export function FileAttachControl({
  value,
  onChange,
  isImage,
  disabled,
  fieldname,
}: {
  value: string;
  onChange: (nextUrl: string) => void;
  isImage: boolean;
  disabled: boolean;
  fieldname: string;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);

  const handleSelectFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const uploaded = await doctypeApi.uploadFile(file, { isPrivate: true, fieldname });
      onChange(uploaded.file_url);
      notify.success(`Đã tải lên: ${uploaded.file_name}`);
    } catch (err) {
      notify.error(extractFrappeError(err));
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = '';
    }
  };

  const showPreview = Boolean(value) && (isImage || IMAGE_EXT_RE.test(value));

  return (
    <div className="flex flex-col gap-2">
      <input
        ref={inputRef}
        type="file"
        accept={isImage ? 'image/*' : undefined}
        className="hidden"
        disabled={disabled || uploading}
        onChange={handleSelectFile}
      />

      <div className="flex flex-wrap items-center gap-2">
        <Button
          size="sm"
          variant="default"
          disabled={disabled}
          isLoading={uploading}
          onClick={() => inputRef.current?.click()}
        >
          <Upload className="size-4" />
          {value ? 'Thay tệp khác' : isImage ? 'Tải ảnh lên' : 'Tải tệp lên'}
        </Button>

        {value ? (
          <>
            <a
              href={value}
              target="_blank"
              rel="noreferrer"
              className="inline-flex max-w-full items-center gap-1.5 truncate text-label text-primary-ink underline-offset-2 hover:underline"
            >
              <Document className="size-4 shrink-0" />
              <span className="truncate">{value.split('/').pop() || value}</span>
            </a>
            {!disabled ? (
              <IconButton
                size="sm"
                tone="danger"
                label="Xóa tệp đính kèm"
                icon={<Close className="size-4" />}
                onClick={() => onChange('')}
              />
            ) : null}
          </>
        ) : (
          <span className="text-caption text-muted-foreground">Chưa có tệp đính kèm (lưu private)</span>
        )}
      </div>

      {showPreview ? (
        <div className="overflow-hidden rounded-control border border-border bg-muted p-2">
          <img
            src={value}
            alt={fieldname}
            className="max-h-48 w-auto rounded-inner object-contain"
          />
        </div>
      ) : null}
    </div>
  );
}
