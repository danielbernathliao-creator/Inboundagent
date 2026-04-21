export interface ProcessedEmail {
  id: number;
  message_id: string;
  from_email: string;
  sender_name: string;
  company: string | null;
  subject: string;
  body: string;
  intent: 'inquiry' | 'lead' | 'recruiting' | 'spam' | 'other';
  key_information: string;
  priority: 'high' | 'medium' | 'low';
  suggested_reply: string | null;
  processed_at: string;
  created_at: string;
}

export interface EmailListResponse {
  emails: ProcessedEmail[];
  total: number;
  limit: number;
  offset: number;
}

export interface ProcessResponse {
  processed: number;
  emails: ProcessedEmail[];
}
