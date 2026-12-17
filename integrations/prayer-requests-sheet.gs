/**
 * JGM website → JGM_Master_Directory, "Website prayer requests" tab.
 *
 * Paste this into the sheet: Extensions → Apps Script (replace any sample code),
 * then:
 *   1. Run `setup` once (allow access when Google asks). It creates a secret
 *      token and shows it in the log (View → Logs / Execution log).
 *   2. Deploy → New deployment → type "Web app":
 *        Execute as: Me    Who has access: Anyone
 *      Copy the Web app URL.
 *   3. On Render (jgm-backend → Environment) add:
 *        PRAYER_SHEET_WEBHOOK_URL = the Web app URL
 *        PRAYER_SHEET_TOKEN       = the token from step 1
 *
 * Only requests carrying the token are accepted. Each prayer request becomes
 * one row; if the mobile number matches a household (Households, column D or
 * L), its Household ID is filled in.
 */

const TAB = 'Website prayer requests';
const HOUSEHOLDS = 'Households';

function setup() {
  const props = PropertiesService.getScriptProperties();
  let token = props.getProperty('PRAYER_SHEET_TOKEN');
  if (!token) {
    token = Utilities.getUuid().replace(/-/g, '') + Utilities.getUuid().replace(/-/g, '');
    props.setProperty('PRAYER_SHEET_TOKEN', token);
  }
  Logger.log('PRAYER_SHEET_TOKEN for Render: ' + token);
  if (!SpreadsheetApp.getActive().getSheetByName(TAB)) {
    throw new Error('Tab "' + TAB + '" is missing');
  }
}

/** Opening the web app URL in a browser just confirms it is running. */
function doGet() {
  return reply({ ok: true, status: 'JGM prayer request receiver is running' });
}

function doPost(e) {
  try {
    const data = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    const token = PropertiesService.getScriptProperties().getProperty('PRAYER_SHEET_TOKEN');
    if (!token || data.token !== token) return reply({ ok: false, error: 'unauthorised' });

    const lock = LockService.getScriptLock();
    lock.waitLock(20000);
    try {
      const sheet = SpreadsheetApp.getActive().getSheetByName(TAB);
      // Same request sent twice (retry)? Keep a single row.
      const ids = sheet.getRange(2, 2, Math.max(sheet.getLastRow() - 1, 1), 1).getValues().flat();
      if (ids.indexOf(data.request_id) === -1) {
        sheet.appendRow([
          clean(data.received_on),
          clean(data.request_id),
          clean(data.name),
          clean(data.mobile),
          clean(data.email),
          clean(data.request),
          clean(data.keep_private),
          householdFor(data.mobile),
          'New',
          '',
          ''
        ]);
      }
    } finally {
      lock.releaseLock();
    }
    return reply({ ok: true });
  } catch (err) {
    return reply({ ok: false, error: String(err) });
  }
}

/** Last 10 digits, so +91 98480 12345 and 9848012345 match. */
function digits(value) {
  const d = String(value || '').replace(/\D/g, '');
  return d.length >= 10 ? d.slice(-10) : '';
}

function householdFor(mobile) {
  const target = digits(mobile);
  if (!target) return '';
  const sheet = SpreadsheetApp.getActive().getSheetByName(HOUSEHOLDS);
  if (!sheet || sheet.getLastRow() < 2) return '';
  const rows = sheet.getRange(2, 1, sheet.getLastRow() - 1, 12).getValues();
  for (const row of rows) {
    // A = Household ID, D = Mobile, L = Mobile (updated)
    if (digits(row[3]) === target || digits(row[11]) === target) return row[0];
  }
  return '';
}

/** Stop text that starts with = + - @ from being read as a formula. */
function clean(value) {
  const s = String(value == null ? '' : value).slice(0, 5000);
  return /^[=+\-@]/.test(s) ? "'" + s : s;
}

function reply(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
