import { AssetTag } from "./cases";
import { Language, TranslationKey, translate } from "./localization";

const BUCKET_MAP: Record<AssetTag, TranslationKey> = {
  STANDARD: "bucketStandard",
  SMA_0: "bucketSma0",
  SMA_1: "bucketSma1",
  SMA_2: "bucketSma2",
  NPA: "bucketNpa",
};

const WHO_MAP: Record<string, TranslationKey> = {
  BORROWER: "whoBorrower",
  GUARANTOR: "whoGuarantor",
  OTHER_PERSON: "whoOtherPerson",
  NO_ANSWER: "whoNoAnswer",
  UNREACHABLE: "whoUnreachable",
  WRONG_NUMBER: "whoWrongNumber",
  NOBODY_HOME: "whoNobodyHome",
  ADDRESS_NOT_FOUND: "whoAddressNotFound",
  SHIFTED: "whoShifted",
};

const RESULT_MAP: Record<string, TranslationKey> = {
  PROMISED: "resPromised",
  PAID_NOW: "resPaidNow",
  CLAIMS_PAID: "resClaimsPaid",
  DISPUTE: "resDispute",
  CALLBACK: "resCallback",
  REFUSED: "resRefused",
  HARDSHIP: "resHardship",
};

const DISPUTE_MAP: Record<string, TranslationKey> = {
  PAID_CLAIM: "disputePaidClaim",
  AMOUNT_WRONG: "disputeAmountWrong",
  NOT_MY_LOAN: "disputeNotMyLoan",
  AGENT_CONDUCT: "disputeAgentConduct",
  OTHER: "disputeOther",
};

const CHANNEL_MAP: Record<string, TranslationKey> = {
  SMS: "chSms",
  EMAIL: "chEmail",
  WHATSAPP: "chWhatsapp",
  BRIDGE: "chBridge",
};

const TEMPLATE_MAP: Record<string, TranslationKey> = {
  OVERDUE_NOTICE: "tplOverdueNotice",
  REMINDER: "tplReminder",
  PTP_DUE: "tplPtpDue",
  PAYMENT_RECEIVED: "tplPaymentReceived",
  AGENT_ASSIGNED: "tplAgentAssigned",
};

const TASK_MAP: Record<string, TranslationKey> = {
  FOLLOW_UP_CALL: "taskFollowUpCall",
  FOLLOW_UP_REST: "taskFollowUpRest",
  CALL_REMINDER: "taskCallReminder",
};

const ACTION_MAP: Record<string, TranslationKey> = {
  OUTCOME: "actOutcome",
  PROMISE: "actPromise",
  DISPUTE: "actDispute",
  VISIT_CHECKIN: "actVisitCheckin",
  CASH: "actCash",
  NOTE_TEXT: "actNoteText",
  NOTE_VOICE: "actNoteVoice",
  MFI_MEETING: "actMfiMeeting",
  CALL_REMINDER: "actCallReminder",
};

function mapOrRaw(map: Record<string, TranslationKey>, value: string | null | undefined, lang: Language): string {
  if (!value) return "";
  const key = map[value];
  return key ? translate(lang, key) : value;
}

export const formatBucket = (tag: AssetTag, lang: Language): string => translate(lang, BUCKET_MAP[tag]);
export const whoLabel = (who: string, lang: Language): string => mapOrRaw(WHO_MAP, who, lang);
export const resultLabel = (res: string, lang: Language): string => mapOrRaw(RESULT_MAP, res, lang);
export const disputeLabel = (dType: string, lang: Language): string => mapOrRaw(DISPUTE_MAP, dType, lang);
export const channelLabel = (ch: string | null | undefined, lang: Language): string => mapOrRaw(CHANNEL_MAP, ch, lang);
export const templateLabel = (tpl: string | null | undefined, lang: Language): string => mapOrRaw(TEMPLATE_MAP, tpl, lang);
export const taskKindLabel = (kind: string, lang: Language): string => mapOrRaw(TASK_MAP, kind, lang);
export const actionLabel = (actionType: string, lang: Language): string => mapOrRaw(ACTION_MAP, actionType, lang);
