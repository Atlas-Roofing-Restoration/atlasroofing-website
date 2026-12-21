/*
 * Google Ads conversion tracking for atlasroofingrestoration.com
 * Loaded on every page, right after the Google tag (gtag.js) in <head>.
 *
 * Google Ads account tag: AW-16696619581
 * What this file does:
 *   1. Connects the site to Google Ads (so ad clicks can be matched to leads).
 *   2. Call tracking: for visitors who arrived from an ad, Google swaps
 *      (216) 888-3208 for a forwarding number that rings the same line.
 *      Everyone else sees the normal number.
 *   3. Form lead: counts a lead when the /thankyou/ page loads.
 *   4. Text and email taps: counted for reporting only (not used for bidding).
 *
 * Reference: project doc "google-ads-tracking-setup" lists each code and its goal.
 */
(function () {
  if (typeof window.gtag !== 'function') { return; }

  var AW_ID = 'AW-16696619581';
  var SEND_TO = {
    formLead:  AW_ID + '/fy8LCNWN4L0aEL3kyJk-',   // Lead Form Conversion (thankyou page)
    siteCall:  AW_ID + '/UK1aCIGG1rwaEL3kyJk-',   // Phone Call Tracking (calls from website)
    textTap:   AW_ID + '/VMPYCL3L2tEdEL3kyJk-',   // Text link tap (website)
    emailTap:  AW_ID + '/w2ItCMy95dEdEL3kyJk-'    // Email link tap (website)
  };

  // 1. Connect the site to Google Ads.
  gtag('config', AW_ID);

  // 2. Website call tracking (number swap for ad visitors only).
  gtag('config', SEND_TO.siteCall, {
    phone_conversion_number: '(216) 888-3208'
  });

  // 3. Form lead: the forms send people to /thankyou/ after a successful submit.
  if (/^\/thankyou\/?$/.test(window.location.pathname)) {
    gtag('event', 'conversion', { send_to: SEND_TO.formLead });
  }

  // 4. Text and email link taps.
  document.addEventListener('click', function (e) {
    var target = e.target;
    if (!target || typeof target.closest !== 'function') { return; }
    if (target.closest('a[href^="sms:"]')) {
      gtag('event', 'conversion', { send_to: SEND_TO.textTap, value: 1.0, currency: 'USD' });
      return;
    }
    if (target.closest('a[href^="mailto:"]')) {
      gtag('event', 'conversion', { send_to: SEND_TO.emailTap, value: 1.0, currency: 'USD' });
    }
  }, true);
})();
