export type FrappeFieldType =
  | 'Data'
  | 'Link'
  | 'Dynamic Link'
  | 'Select'
  | 'Int'
  | 'Float'
  | 'Currency'
  | 'Percent'
  | 'Check'
  | 'Date'
  | 'Datetime'
  | 'Time'
  | 'Text'
  | 'Small Text'
  | 'Long Text'
  | 'Text Editor'
  | 'Code'
  | 'Read Only'
  | 'Attach'
  | 'Attach Image'
  | 'Table'
  | 'Section Break'
  | 'Column Break'
  | 'Tab Break'
  | 'HTML'
  | 'Button'
  | 'Fold'
  | (string & {});

export interface FrappeDocField {
  fieldname: string;
  label?: string;
  fieldtype: FrappeFieldType;
  options?: string;
  reqd?: 0 | 1;
  read_only?: 0 | 1;
  hidden?: 0 | 1;
  in_list_view?: 0 | 1;
  in_standard_filter?: 0 | 1;
  allow_on_submit?: 0 | 1;
  is_custom_field?: 0 | 1;
  default?: string;
  description?: string;
  depends_on?: string;
  permlevel?: number;
}

export interface FrappeDocPerm {
  role: string;
  permlevel?: number;
  read?: 0 | 1;
  write?: 0 | 1;
  create?: 0 | 1;
  delete?: 0 | 1;
  submit?: 0 | 1;
  cancel?: 0 | 1;
}

export interface FrappeDocTypeMeta {
  name: string;
  module?: string;
  title_field?: string;
  search_fields?: string;
  is_submittable?: 0 | 1;
  issingle?: 0 | 1;
  track_changes?: 0 | 1;
  fields: FrappeDocField[];
  permissions?: FrappeDocPerm[];
}

export type FrappeDocRecord = Record<string, unknown> & {
  name: string;
  docstatus?: 0 | 1 | 2;
  modified?: string;
  creation?: string;
  owner?: string;
};

export interface FrappeLinkOption {
  value: string;
  description?: string;
}
