# מחשבון תקציב שונית / הים - מסמך פרמטרים מלא

מקור: `index.html` (2,419 שורות, קובץ יחיד), גרסת כלי `APP_VERSION = '2.0.1'`. כל מספרי השורות מתייחסים לקובץ הזה.
כל ערך כאן הועתק מהמקור. ערכים שחושבו (ולא כתובים במקור) מסומנים "מחושב". התנהגות שנבדקה בהרצת העמוד ב-Chromium ללא ממשק מסומנת "נבדק בהרצה".
הערה: בטקסטים במקור מופיע התו "–" (en dash, U+2017). במסמך הזה הוא הוחלף ב-"-" בציטוטים.

מבנה הקובץ: `<head>` ו-CSS בשורות 1-137, HTML בשורות 138-734, JavaScript בשורות 736-2417.

סדר ה-JavaScript: קבועים ותצורה (742-1111), פונקציות עזר (1113-1127), שכבת הפרמטרים (1129-1256), מצב (1258-1339), רינדור ומסלולים (1341-1622), חישוב (1624-1903), תרחישים / השוואה / ייצוא / טעינה (1905-2167), `window.BudgetAPI` (2169-2253), toast והעתקה (2255-2340), אתחול (2342-2416).

---

## 1. קבועים ואובייקטי תצורה

### 1.1 קבועים סקלריים

| שם | ערך | יחידה | משמעות | שורה |
|---|---|---|---|---|
| `APP_VERSION` | `'2.0.1'` | - | מספר גרסת הכלי. מוצג בתחתית העמוד (`app-version`, 732, 2360), נכתב לקובץ הייצוא כ-`appVersion` (2115) ונחשף כ-`BudgetAPI.version` (2174) | 742 |
| `MAX_SENIORITY_YEARS` | `20.16` | שנים | מספר שנות הוותק לזכאות מלאה | 744 |
| `POINT_VALUE_NIS` | `60000` | ₪ לשנת ותק | שווי שנת ותק אחת | 745 |
| `BASE_HOUSE_VALUE` | `Math.round(MAX_SENIORITY_YEARS * POINT_VALUE_NIS)` = 1,209,600 (מחושב, תואם להערה בשורה 739) | ₪ | "בסיס בית (מעטפת)", זהה בשתי השכונות | 746 |
| `SHORT_LOAN_YEARS` | `7` | שנים | תקופת ההלוואה הרגילה והקצרה (פער) | 749 |
| `SHORT_LOAN_RATE` | `7.0` | % שנתי | ריבית ההלוואה הקצרה | 750 |
| `B1_MIN_EQUITY_PCT` | `25` | % | הון עצמי מינימלי במזומן מתוך סל 1 (קבוע, אין לו פקד) | 752 |
| `INDEX_PRESETS` | `{ minimal: 3, realistic: 5, upgraded: 6.5 }` | % | אחוז הצמדה לפי תרחיש בסיס | 859 |
| `BUFFER_PRESETS` | `{ minimal: 10, realistic: 15, upgraded: 15 }` | % | אחוז בלת"מ לפי תרחיש בסיס | 860 |
| `PRESET_LEVELS` | `['minimal', 'realistic', 'upgraded']` | - | רשימת תרחישי הבסיס התקפים | 861 |
| `PRESET_LABELS` | `{ minimal: 'מינימום הכרחי', realistic: 'ריאלי מומלץ', upgraded: 'משודרג' }` | - | שמות התרחישים לטאב ההשוואה | 862 |
| `INPUT_RESOLUTION` | `0.01` | - | `step` של כל שדות ההקלדה (העיגול עצמו נעשה ב-`round2`, 1121-1123) | 864 |
| `STORAGE_KEY` | `'shunit-hayam-budget.scenarios.v1'` | - | מפתח ה-`localStorage` של רשימת התרחישים | 869 |
| `FILE_APP_ID` | `'shunit-hayam-budget'` | - | מזהה היישום בקובץ הייצוא, וגם תחילית שם הקובץ | 870 |
| `FILE_FORMAT_VERSION` | `1` | - | גרסת פורמט קובץ הייצוא | 871 |

### 1.2 ערכים קבועים שכתובים בתוך פונקציות (לא כקבוע בעל שם)

| ערך | משמעות | שורה |
|---|---|---|
| `0.16` | `step` של סליידר הוותק ב-`getParamRange` (כפול ל-`step="0.16"` ב-HTML, שורה 288) | 1151 |
| `'realistic'` | תרחיש הבסיס כשאין אחר: `basePreset` ב-`normalizeState`, `presetLevel` ב-`syncUpperFloorSection`, והתרחיש שמוחל באתחול | 1304, 1512, 2372 |
| `30`, `38` | ספי עומס החזר מההכנסה (%), נבדקים מול האחוז המעוגל | 1716 |
| `100000` | סף "כסף פנוי נמוך" לאזהרה (₪) | 1885 |
| `40` | אורך מרבי לשם תרחיש (`maxlength` ב-HTML ו-`slice(0, 40)` ב-JS) | 203, 1946, 1962, 1993 |
| `3000` | משך הצגת ה-toast (מילישניות) | 2263 |
| `300` | השהיה לפני מדידה חוזרת של רמז הגלילה בטבלת ההשוואה (מילישניות) | 2102 |
| `1000` | השהיה לפני שחרור כתובת ה-Blob של קובץ הייצוא (מילישניות) | 2133 |

`INCOME_STATUS_TEXT` (1898-1903): ארבעת נוסחי מצב העומס לפי `incomeStatus` (`none`, `ok`, `tight`, `high`). ראו 6.4.

### 1.3 `NEIGHBORHOOD_CONFIG` (שורות 757-837)

מבנה: `{ [neighborhoodId]: { id, name, defaultMode, modes: { [modeId]: {...} } } }`.
שדות מסלול: `id`, `label`, `shortLabel`, `badge`, `hasUpperFinish`, `tooltipTitle`, `tooltipText`, ואחד מהשניים: `upperFloor { min, max, presets { minimal, realistic, upgraded }, note }` (כש-`hasUpperFinish: true`) או `shellNotice` (כש-`false`).

#### `shunit` (שורות 758-789)
- `id: 'shunit'`, `name: 'שכונת השונית'`, `defaultMode: 'full'` (759-761)

| מסלול | `label` | `shortLabel` | `badge` | `hasUpperFinish` | `upperFloor.min` | `upperFloor.max` | presets minimal / realistic / upgraded | שורות |
|---|---|---|---|---|---|---|---|---|
| `full` | גמר פנים מלא (מוגדל) | גמר פנים מלא | הנפוץ למשפחות | `true` | 280000 | 430000 | 285000 / 335000 / 390000 | 763-777 |
| `shell` | מעטפת בלבד (ללא גמר) | מעטפת בלבד | דחיית עלות | `false` | - | - | - | 778-787 |

- `full.tooltipTitle`: 'מה זה "גמר פנים מלא" בשונית?' (769). `tooltipText` בשורה 770.
- `full.upperFloor.note` (775): מזכיר 255 אש"ח במכרז קודם, אומדן ריאלי 320-360 אש"ח, אזכור 2 חדרי רחצה.
- `shell.tooltipTitle`: 'מה זה "מעטפת בלבד" בשונית?' (784). `tooltipText` (785) מזכיר קומת קרקע ~120 מ"ר.
- `shell.shellNotice` (786): עלות גמר 0 ₪, ~120 מ"ר, השלמה עתידית יקרה ב-25%-35%.

#### `hayam` (שורות 790-836)
- `id: 'hayam'`, `name: 'שכונת הים'`, `defaultMode: 'full'` (791-793)

| מסלול | `label` | `shortLabel` | `badge` | `hasUpperFinish` | `upperFloor.min` | `upperFloor.max` | presets minimal / realistic / upgraded | שורות |
|---|---|---|---|---|---|---|---|---|
| `full` | עם קומה א' מלאה (65.6 מ"ר) | קומה א' מלאה (65.6 מ"ר) | מקסימום חדרים | `true` | 255000 | 390000 | 255000 / 300000 / 350000 | 795-809 |
| `reduced` | עם קומה א' מצומצמת (45.4 מ"ר) | קומה א' מצומצמת (45.4 מ"ר) | חיסכון ~100 אש"ח | `true` | 195000 | 310000 | 200000 / 235000 / 280000 | 810-824 |
| `none` | בלי קומה א' (קומת קרקע בלבד) | בלי קומה א' | תקציב מינימלי | `false` | - | - | - | 825-834 |

- `full.tooltipText` (802): 65.6 מ"ר, 3 חדרים/יחידת הורים, קומת קרקע 97 מ"ר. `note` (807): 255 אש"ח, קרוב ל-300 אש"ח, אומדן 290-330 אש"ח.
- `reduced.tooltipText` (817): קטנה בכ-20 מ"ר, 45.4 במקום 65.6 מ"ר, 2 חדרים וחדר רחצה. `note` בשורה 822.
- `none.tooltipText` (832): קומת קרקע 97 מ"ר. `shellNotice` (833): 97 מ"ר, 2 חדרים כולל ממ"ד.

המחרוזות `note` ו-`shellNotice` מכילות HTML (`<strong>`) ומוזרקות דרך `innerHTML` (1517, 1521).

### 1.4 `mandatoryItems` - סעיפי חובה, כולם בסל 2 (שורות 877-962)

שדות לכל פריט: `id`, `title`, `desc`, `sizeSensitive`, `sizeNote { shunit, hayam }`, `min`, `max`, `step`, `value`, `presetsByContext`. בזמן ריצה נוסף לפריט גם `userEdited` (ראו 3.2).
`value` הוא מקור האמת לערך הסעיף. הערך שבמערך הוא התחלתי בלבד ונדרס ב-`applyPreset('realistic', true)` בזמן `initApp` (2372).
לסעיפי החובה אין מאפיין `basket`: הם נכנסים תמיד לסל 2 (1681).
מפתחות `presetsByContext`: `shunit_full`, `shunit_shell`, `hayam_full`, `hayam_reduced`, `hayam_none`. כל תא: minimal / realistic / upgraded (₪).

| `id` | `title` | min | max | step | value | shunit_full | shunit_shell | hayam_full | hayam_reduced | hayam_none | שורות |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `kitchen` | מטבח (לאחר זיכוי קיבוץ) | 35000 | 150000 | 5000 | 70000 | 50000 / 70000 / 115000 | 50000 / 70000 / 115000 | 45000 / 65000 / 105000 | 45000 / 65000 / 105000 | 45000 / 65000 / 105000 | 878-898 |
| `ac` | מיזוג אוויר (צנרת, יחידות והתקנה) | 20000 | 90000 | 5000 | 55000 | 40000 / 55000 / 75000 | 25000 / 35000 / 50000 | 35000 / 45000 / 65000 | 30000 / 40000 / 60000 | 20000 / 30000 / 45000 | 899-919 |
| `yard` | ריצוף מרפסות, פיתוח חצר ומחסן | 15000 | 75000 | 5000 | 35000 | 20000 / 35000 / 55000 | 20000 / 35000 / 55000 | 15000 / 25000 / 45000 | 15000 / 25000 / 45000 | 15000 / 25000 / 45000 | 920-940 |
| `pergola` | קירוי והצללת פרגולות | 10000 | 45000 | 2500 | 20000 | 12500 / 20000 / 35000 | 12500 / 20000 / 35000 | 10000 / 15000 / 27500 | 10000 / 15000 / 27500 | 10000 / 15000 / 27500 | 941-961 |

כל ארבעת הפריטים: `sizeSensitive: true`, עם `sizeNote` נפרד ל-`shunit` ול-`hayam` (883-886, 904-907, 925-928, 946-949).

### 1.5 `upgradeItems` - שדרוגים, שינויי דיירים וליווי (שורות 968-1111)

לכל פריט כאן יש גם מאפיין `basket` (1 או 2).

| `id` | `title` | `basket` | sizeSensitive | min | max | step | value | shunit_full | shunit_shell | hayam_full | hayam_reduced | hayam_none | שורות |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `carpentry` | נגרות, ארונות קיר וחדרי רחצה | 2 | true | 15000 | 115000 | 5000 | 55000 | 30000 / 55000 / 90000 | 20000 / 35000 / 60000 | 25000 / 50000 / 85000 | 20000 / 40000 / 70000 | 15000 / 30000 / 50000 | 969-990 |
| `tiling_bath` | שדרוג ריצוף, חיפויים וכלים סניטריים | 1 | true | 10000 | 85000 | 5000 | 45000 | 20000 / 45000 / 70000 | 15000 / 30000 / 50000 | 15000 / 35000 / 60000 | 15000 / 30000 / 50000 | 10000 / 25000 / 40000 | 991-1012 |
| `aluminum` | שדרוגי אלומיניום ופתחים | 1 | true | 0 | 65000 | 5000 | 35000 | 20000 / 35000 / 55000 | 15000 / 30000 / 45000 | 15000 / 25000 / 45000 | 15000 / 25000 / 40000 | 10000 / 20000 / 35000 | 1013-1034 |
| `electric` | חשמל, תקשורת ותאורה | 2 | true | 7500 | 50000 | 2500 | 25000 | 15000 / 25000 / 40000 | 10000 / 17500 / 27500 | 12500 / 20000 / 35000 | 10000 / 17500 / 30000 | 7500 / 15000 / 25000 | 1035-1056 |
| `tenant_changes` | שינויי דיירים (חלוקה פנימית / רחצה) | 1 | false | 0 | 80000 | 5000 | 25000 | 0 / 25000 / 55000 | 0 / 10000 / 25000 | 0 / 20000 / 50000 | 0 / 15000 / 40000 | 0 / 10000 / 25000 | 1057-1074 |
| `appliances_move` | מוצרי חשמל, מקלחונים, וילונות ומעבר | 2 | false | 10000 | 60000 | 5000 | 25000 | 15000 / 25000 / 45000 | 15000 / 25000 / 40000 | 15000 / 25000 / 45000 | 15000 / 25000 / 40000 | 15000 / 25000 / 40000 | 1075-1092 |
| `pro_guidance` | ליווי מקצועי (מעצבת / ייעוץ משכנתא / בדק בית) | 2 | false | 0 | 65000 | 5000 | 25000 | 5000 / 25000 / 50000 | 5000 / 15000 / 35000 | 5000 / 25000 / 50000 | 5000 / 20000 / 45000 | 5000 / 15000 / 35000 | 1093-1110 |

שיוך הסלים שמור על הפריט עצמו במאפיין `basket` (971, 993, 1015, 1037, 1059, 1077, 1095). `computeBudget` מסנן `upgradeItems` לפי `basket === 1` (1678), וכל פריט שדרוג אחר נכנס לסל 2 (1679). ההערה בשורה 966 מתעדת את החלוקה.

### 1.6 `STATIC_PARAMS` ו-`paramValues` - הפרמטרים שאינם סעיפי עלות (שורות 848-858)

`paramValues` (848) מחזיק את הערך הנוכחי של 8 הפרמטרים האלה. `STATIC_PARAMS` (849-858) מתאר אותם:

| `key` | `slider` | `unit` | `label` | `clearsPreset` | שורה |
|---|---|---|---|---|---|
| `seniority` | `slider-seniority` | שנים | שנות ותק | - | 850 |
| `upperFloor` | `slider-upper-floor` | ₪ | גמרים קומה א' | `true` | 851 |
| `indexation` | `slider-indexation` | % | הצמדה למדד | `true` | 852 |
| `buffer` | `slider-buffer` | % | רזרבת בלת"ם | `true` | 853 |
| `equity` | `slider-equity` | ₪ | כסף פנוי בצד | - | 854 |
| `years` | `slider-years` | שנים | תקופת המשכנתא | - | 855 |
| `rate` | `slider-rate` | % | ריבית משכנתא | - | 856 |
| `income` | `slider-income` | ₪ | הכנסה נטו חודשית | - | 857 |

11 סעיפי העלות מקבלים הגדרה מקבילה מ-`getParamDef` (1135-1141): `key` = `item.id`, `slider` = `` `slider-${key}` ``, `unit: '₪'`, `label: item.title`, `clearsPreset: true`.
סה"כ 19 מפתחות פרמטר, בסדר ש-`allParamKeys()` מחזיר (1143-1145): `seniority`, `upperFloor`, `indexation`, `buffer`, `equity`, `years`, `rate`, `income`, `kitchen`, `ac`, `yard`, `pergola`, `carpentry`, `tiling_bath`, `aluminum`, `electric`, `tenant_changes`, `appliances_move`, `pro_guidance`.

---

## 2. פקדי קלט

לכל אחד מ-19 הפרמטרים יש שני פקדים: סליידר (`type="range"`) ושדה הקלדה (`type="number"`, `step="0.01"`, id בתבנית `num-<key>`). שניהם רק מציגים את הערך השמור (`paramValues[key]` או `item.value`). כל שינוי עובר דרך `setParam` (ראו 2.4).

### 2.1 סליידרים סטטיים ב-HTML

| id | תווית | min | max | step | `value` ב-HTML | מפתח פרמטר | שורה |
|---|---|---|---|---|---|---|---|
| `slider-seniority` | שנות הוותק המצרפי של התא המשפחתי: (ה-`label` מצביע על `num-seniority`, 278) | 0 | 20.16 | 0.16 | 12 | `seniority` | 288 |
| `slider-upper-floor` | גמרים לקומה א' | 280000 | 430000 | 5000 | 335000 | `upperFloor` | 339 |
| `slider-indexation` | הצמדה צפויה למדד עד מועדי התשלום בפועל | 0 | 10 | 0.5 | 5 | `indexation` | 407 |
| `slider-buffer` | רזרבת בלת"מים (Buffer) - המלצה מקצועית: 10%-15% | 5 | 20 | 1 | 15 | `buffer` | 427 |
| `slider-equity` | כסף פנוי שיש לכם בצד: | 0 | 1500000 | 25000 | 350000 | `equity` | 583 |
| `slider-years` | תקופת המשכנתא | 10 | 25 | 1 | 20 | `years` | 612 |
| `slider-rate` | ריבית משכנתא | 4.0 | 7.5 | 0.1 | 5.3 | `rate` | 619 |
| `slider-income` | הכנסה חודשית נטו של הבית: | 10000 | 45000 | 1000 | 22000 | `income` | 678 |

- מאפייני `value` ב-HTML הם מקור ברירות המחדל: `initApp` קורא אותם אל `paramValues` (2364-2368). מיד אחר כך `applyPreset('realistic', true)` (2372) דורס את `upperFloor`, `indexation` ו-`buffer` בערכי התרחיש.
- `max` של `slider-seniority` נכתב מחדש מ-`MAX_SENIORITY_YEARS` באתחול (2363).
- `min` / `max` של `slider-upper-floor` נכתבים לפי המסלול ב-`syncUpperFloorSection` (1510-1511). ה-`step` שלו לא משתנה (נשאר 5000).
- טווח הפרמטר נקבע ב-`getParamRange` (1148-1159): לסעיף עלות מ-`item.min` / `item.max` / `item.step`. ל-`seniority` 0 עד `MAX_SENIORITY_YEARS` בצעד 0.16. ל-`upperFloor` מהמסלול (ובמסלול ללא גמר: 0 עד ה-`max` הנוכחי של הסליידר ב-DOM). לשאר: ממאפייני `min` / `max` / `step` של הסליידר ב-DOM.

תוויות קצה סטטיות מתחת לסליידרים:
- הצמדה (409-411): "0% (תשלום מיידי)", "5% (כ-2.5% לשנה)", "10% (עיכוב / אינפלציה)".
- בלת"מ (429-431): "5% (סיכון גבוה)", "15% (סטנדרט מקצועי)", "20% (שמרני)".
- כסף פנוי (585-587): "0 ₪", "750 אש"ח", "1.5 מיליון ₪".
- הכנסה (680-682): "10,000 ₪", "27,000 ₪", "45,000 ₪".
- קומה א' (336-337): `upper-floor-min-label`, `upper-floor-max-label` - מתעדכנות ב-JS (1515-1516).

### 2.2 סליידרים דינמיים (נוצרים ב-`renderSliderGroup`, שורות 1463-1497)

11 סליידרים: `slider-{id}` לכל פריט ב-`mandatoryItems` (מכל `mandatory-items-container`, שורה 359) וב-`upgradeItems` (מכל `upgrade-items-container`, שורה 377).
ids: `slider-kitchen`, `slider-ac`, `slider-yard`, `slider-pergola`, `slider-carpentry`, `slider-tiling_bath`, `slider-aluminum`, `slider-electric`, `slider-tenant_changes`, `slider-appliances_move`, `slider-pro_guidance`.
- סוג range. `min`/`max`/`step`/`value` מהפריט (1487). טווחים בטבלאות 1.4 ו-1.5.
- תווית: `item.title`, מתחתיה `item.desc`, ואם `sizeSensitive` וקיים `sizeNote` לשכונה - תג עם "📐" (1468-1472, 1479-1481).
- תוויות קצה: `formatNIS(item.min)` ו-`formatNIS(item.max)` (1489-1490).
- אחרי יצירת כל פריט נקרא `bindParamControls([item.id])` (1495), שמחבר את הסליידר, יוצר את שדה ההקלדה ומסנכרן את שניהם.
- צבע הערך: `text-indigo-901` לחובה, `text-violet-901` לשדרוגים (1330-1331, 1576-1577, 1613-1614).
- המכלים נבנים מחדש (וכל הפקדים שבהם נוצרים מחדש) באתחול, בהחלפת שכונה / מסלול וב-`setState`. לחיצה על כפתור תרחיש מעדכנת ערכים במקום.

### 2.3 שדות הקלדה (`num-<key>`)

| id | מקור | שורה |
|---|---|---|
| `num-seniority` | קיים ב-HTML: `min="0" max="20.16" step="0.01" value="12"` | 282 |
| `num-upperFloor`, `num-indexation`, `num-buffer`, `num-equity`, `num-years`, `num-rate`, `num-income` | נוצרים ב-`ensureNumberField` מיד אחרי הסליידר (`insertAdjacentElement('afterend', ...)`) | 1219-1233 |
| `num-kitchen`, `num-ac`, `num-yard`, `num-pergola`, `num-carpentry`, `num-tiling_bath`, `num-aluminum`, `num-electric`, `num-tenant_changes`, `num-appliances_move`, `num-pro_guidance` | נוצרים באותה פונקציה בכל רינדור של `renderSliderGroup` | 1219-1233, 1495 |

- ה-id נגזר ממפתח הפרמטר ולא מה-id של הסליידר: `num-upperFloor` (ולא `num-upper-floor`).
- שדה שנוצר ב-JS: שורה עם המחלקה `no-print`, `step="0.01"`, `inputmode="decimal"`, `aria-label` "הקלדת ערך מדויק: <label>", ולצדו יחידת המידה (1226-1230).
- `min` / `max` של השדה נכתבים בכל `syncControl` לפי הטווח הנוכחי (1186-1187). ה-`step` נקבע ל-`INPUT_RESOLUTION` (1236).
- אירוע `input` (1238): `setParam(key, num.value, { lenient: true, skipNumberField: true })` - הערך נכנס מיד לחישוב, והשדה עצמו לא משוכתב בזמן ההקלדה.
- אירוע `change` (יציאה מהשדה, 1240): השדה מציג את הערך שנקבע בפועל, `formatYears(getParam(key))`.
- `num-upperFloor` נמצא בתוך `upper-floor-controls`, ולכן מוסתר במסלולים ללא גמר.

### 2.4 `setParam(key, raw, opts)` - נקודת הכניסה היחידה לשינוי ערך (1200-1216)

משמשת את הסליידרים (1247), את שדות ההקלדה (1238) ואת ה-API.
1. מפתח לא מוכר: `throw new Error('Unknown parameter: ...')` (1202).
2. `val` = `raw` אם הוא מספר, אחרת `parseFloat(raw)` (1203).
3. ערך לא סופי (NaN / Infinity): בלי `opts.lenient` נזרקת שגיאה `Invalid value for ...`. עם `opts.lenient` (שדות ההקלדה) הערך נקבע ל-`min` של הטווח (1204-1207).
4. `clampToRange` (1161-1164): הגבלה ל-`min`..`max` ואז `round2` (עיגול ל-0.01).
5. שמירה ב-`item.value` או ב-`paramValues[key]` (`storeParam`, 1172-1175).
6. לסעיף עלות: `item.userEdited = true` (1210). ל-`upperFloor`: `upperFloorEdited = true` (1211).
7. אם להגדרה יש `clearsPreset` (11 הסעיפים, `upperFloor`, `indexation`, `buffer`): `clearActivePresets()` (1212).
8. `syncControl(key, opts.skipNumberField)` (1178-1190): כותב את הערך לסליידר, מעדכן `min` / `max` של שדה ההקלדה, וכותב את הערך לשדה (אלא אם `skipNumberField`).
9. `recalculateAll()` אלא אם `opts.silent` (1214).
10. מחזירה את הערך שנקבע בפועל.

הסליידר עצמו יכול להציג רק כפולות של ה-`step` שלו. כשהערך השמור אינו כפולה כזו (למשל אחרי הקלדה), הדפדפן מציב את הידית בצעד הקרוב, והערך השמור נשאר מקור האמת (נבדק בהרצה: ותק 8.56 שמור, `slider-seniority.value` מחזיר "8.64").

### 2.5 כפתורים ופקדים נוספים

| id / מיקום | טקסט | פעולה | שורות |
|---|---|---|---|
| `btn-shunit` | שכונת השונית | `setNeighborhood('shunit')` | 167 |
| `btn-hayam` | שכונת הים | `setNeighborhood('hayam')` | 170 |
| `tab-btn-calculator` | מחשבון | `showTab('calculator')` | 199 |
| `tab-btn-compare` | השוואת תרחישים (N), N בתוך `scenario-count` | `showTab('compare')` | 200 |
| `scenario-name` | שדה טקסט, placeholder "שם התרחיש (לא חובה)", `maxlength="40"` | Enter שומר תרחיש (2381-2383) | 203 |
| `btn-save-scenario` | שמור תרחיש | `saveScenarioFromUI()` | 205 |
| `btn-export` | ייצוא לקובץ | `exportToFile()` | 206 |
| `btn-import` | טעינה מקובץ | פותח את `import-file` | 207 |
| `import-file` | `input type="file"` מוסתר, `accept=".json,application/json"` | `change`: `handleImportFile` ואז איפוס השדה (2377-2380) | 208 |
| `preset-minimal` | מינימום הכרחי | `applyPreset('minimal')` | 242 |
| `preset-realistic` | ריאלי מומלץ (מסומן כברירת מחדל) | `applyPreset('realistic')` | 245 |
| `preset-upgraded` | משודרג | `applyPreset('upgraded')` | 248 |
| כרטיסי מסלול בתוך `mode-buttons-container` (ללא id, `div role="button" tabindex="0"`) | `mode.label` + `mode.badge` | `setBuildMode(mode.id)` בלחיצה, Enter או רווח | 1353-1388 |
| כפתור "?" בכל כרטיס מסלול | ? | לחיצה: `toggleModeTooltip` (עם `stopPropagation`). ריחוף: `previewModeTooltip` / `resetTooltipPreview` | 1377-1385 |
| כפתורי מעבר מהיר בתוך `section2-quick-switch` (ללא id) | `mode.shortLabel` | `setBuildMode(mode.id)` | 1392-1404 |
| "✕" בתוך תיבת ההסבר (רק כשההסבר נעוץ) | ✕ | `closeModeTooltip()` | 1436 |
| ללא id | העתק לווטסאפ | `copySummary()` | 520 |
| ללא id | הדפסה / PDF | `window.print()` | 526 |
| ללא id, בטאב ההשוואה | הדפסה | `window.print()` | 717 |
| כפתורי תרחיש בכותרת טבלת ההשוואה (`data-scenario-action`) | טען למחשבון / שנה שם / מחק | ראו סעיף 9 | 2054-2056, 2384-2401 |

מספר כרטיסי המסלול: 2 בשונית (`full`, `shell`), 3 בים (`full`, `reduced`, `none`).

---

## 3. מצב היישום (state)

### 3.1 משתנים גלובליים (שורות 839-872)

| משתנה | ברירת מחדל | ערכים אפשריים | מי משנה |
|---|---|---|---|
| `selectedNeighborhoodId` | `'shunit'` | `'shunit'`, `'hayam'` | `setNeighborhood` (1534), `setState` (1319) |
| `selectedModeId` | `'full'` | שונית: `full`, `shell`. ים: `full`, `reduced`, `none` | `setNeighborhood` (1535), `setBuildMode` (1546), `setState` (1320) |
| `currentPreset` | `'realistic'` | `'minimal'`, `'realistic'`, `'upgraded'`, `null` (אחרי כיוון ידני) | `setActivePresetButton` (1583), דרך `applyPreset`, `clearActivePresets`, `setState` |
| `lastPresetLevel` | `'realistic'` | `'minimal'`, `'realistic'`, `'upgraded'` | `applyPreset` (1600), `setState` (1328). התרחיש האחרון שהוחל, בסיס לסעיפים שלא כוונו ידנית |
| `upperFloorEdited` | `false` | `true` / `false` | `setParam` (1211), `applyPreset` (1601), `setState` (1327) |
| `paramValues` | `{ seniority: 12, upperFloor: 335000, indexation: 5, buffer: 15, equity: 350000, years: 20, rate: 5.3, income: 22000 }` (848) | ראו 1.6 | `storeParam` (1174), `syncUpperFloorSection` (1512), `applyContextChange` (1565), `applyPreset` (1617-1618), `initApp` (2367) |
| `scenarios` | `[]` | מערך `{ id, name, state }` | ראו סעיף 9 |
| `lastResults` | `null` | אובייקט התוצאות האחרון של `computeBudget` | `recalculateAll` (1735) |
| `changeListeners` | `[]` | פונקציות שנרשמו ב-`BudgetAPI.onChange` | 2247, 2250 |
| `activeTooltipModeId` | `null` | id של מסלול או `null` | `toggleModeTooltip`, `closeModeTooltip`, `setNeighborhood`, `setBuildMode`, `setState` |

### 3.2 מצב בתוך מערכי הפריטים
- `item.value` לכל אחד מ-11 הפריטים (4 ב-`mandatoryItems`, 7 ב-`upgradeItems`). אחרי `initApp` הערכים הם תרחיש `realistic` של `shunit_full`:
  kitchen 70000, ac 55000, yard 35000, pergola 20000, carpentry 55000, tiling_bath 45000, aluminum 35000, electric 25000, tenant_changes 25000, appliances_move 25000, pro_guidance 25000.
- `item.userEdited` - נקבע ל-`true` ב-`setParam` (1210), מתאפס ב-`applyPreset` (1609), ונקבע מרשימת `edited` ב-`setState` (1326). לא קיים במערך המקורי (ערך התחלתי `undefined`).

### 3.3 מצב שאינו חלק מה-state
- הטאב המוצג (המחלקה `hidden` על `tab-calculator` / `tab-compare`, 1909-1910) ותוכן השדה `scenario-name`.
- ה-DOM אינו מקור אמת לשום ערך: הסליידרים ושדות ההקלדה רק מציגים. יוצא דופן: `getParamRange` קורא מה-DOM את `min` / `max` / `step` של הסליידרים הסטטיים (1152-1158).

### 3.4 מבנה אובייקט המצב - `getState()` (1260-1273)

```
{
  neighborhood: 'shunit' | 'hayam',
  mode:         מזהה מסלול קיים בשכונה,
  preset:       'minimal' | 'realistic' | 'upgraded' | null,   // currentPreset
  basePreset:   'minimal' | 'realistic' | 'upgraded',          // lastPresetLevel
  values:       { [key]: number },   // כל 19 המפתחות של allParamKeys(), בסדר שבסעיף 1.6
  edited:       [ ... ]              // ids של סעיפים עם userEdited, ובסוף 'upperFloor' אם upperFloorEdited
}
```

ברירת המחדל אחרי אתחול (נבדק בהרצה): `neighborhood: 'shunit'`, `mode: 'full'`, `preset: 'realistic'`, `basePreset: 'realistic'`, `edited: []`, ו-`values`:
seniority 12, upperFloor 335000, indexation 5, buffer 15, equity 350000, years 20, rate 5.3, income 22000, ו-11 הסעיפים כמו ב-3.2.

האובייקט הזה הוא מה שנשמר בתרחיש, נכתב לקובץ הייצוא ומוחזר מה-API.

### 3.5 `normalizeState(input)` (1294-1315)

מקבל מצב חלקי או ממקור חיצוני ומחזיר מצב מלא.
- `input` שאינו אובייקט: שגיאה `State must be an object`.
- `neighborhood`: חסר - השכונה הנוכחית. לא מוכר - שגיאה `Unknown neighborhood: ...`.
- `mode`: חסר - המסלול הנוכחי אם השכונה היא הנוכחית, אחרת `defaultMode`. לא קיים בשכונה - שגיאה `Unknown mode for ...`.
- `basePreset`: מ-`input.basePreset` אם תקף, אחרת מ-`input.preset` אם תקף, אחרת `'realistic'` (1303-1304).
- `preset`: מ-`input.preset` אם תקף, אחרת `null` (1305).
- `values`: לכל אחד מ-19 המפתחות - אם התקבל מספר סופי משתמשים בו, אחרת ב-`presetValueFor` (1275-1288): לסעיף עלות ערך `basePreset` בהקשר, ל-`upperFloor` ערך התרחיש של המסלול (ובמסלול ללא גמר: הערך הנוכחי ב-`paramValues`), ל-`indexation` / `buffer` ערך התרחיש, ולשאר (`seniority`, `equity`, `years`, `rate`, `income`) הערך הנוכחי במחשבון. כל ערך עובר `clampToRange` לטווח של ההקשר המבוקש (1311). מפתחות לא מוכרים ב-`values` נזרקים בשקט.
- `edited`: רק ids של סעיפים קיימים ו-`'upperFloor'` (1313). כל ערך אחר, או `edited` שאינו מערך, נזרק.

### 3.6 `setState(input)` (1317-1335)

מנרמל, קובע שכונה ומסלול, מרנדר כרטיסי מסלול, קורא ל-`syncUpperFloorSection(basePreset)`, שומר את כל 19 הערכים, קובע `userEdited` / `upperFloorEdited` / `lastPresetLevel` / כפתור התרחיש, בונה מחדש את 11 הסליידרים, מסנכרן את כל הפקדים, מחשב מחדש ומחזיר `getState()`.

---

## 4. נוסחאות חישוב

החישוב כולו ב-`computeBudget(state)` (1648-1726): פונקציה שאינה נוגעת ב-DOM, מקבלת אובייקט מצב (3.4) ומחזירה אובייקט תוצאות (4.12). היא משמשת את המסך, את טאב ההשוואה (2000) ואת ה-API (2224).
`recalculateAll()` (1731-1896) קורא ל-`getState()`, ל-`computeBudget`, שומר ב-`lastResults`, מעדכן את ה-DOM וקורא למאזיני `onChange`. הכול עטוף ב-`try/catch` שכותב `console.error` (1893-1895).
חישוב ההלוואה ב-`calculateMonthlyMortgage()` (1627-1641).

`v` = `state.values`. הערכים כבר מוגבלים לטווח ומעוגלים ל-0.01 לפני שהם מגיעים לחישוב (2.4, 3.5).

### 4.1 ותק (1653-1656)
```
seniorityYears = v.seniority
missingYears   = max(0, MAX_SENIORITY_YEARS - seniorityYears)
entitlement    = round(seniorityYears * POINT_VALUE_NIS)
seniorityCost  = round(missingYears * POINT_VALUE_NIS)
```
`BASE_HOUSE_VALUE = round(20.16 * 60000)` (746) מוצג כמו שהוא ואינו נכנס לשום סכום.

### 4.2 גמרים קומה א' (1659)
```
upperFloorCost = mode.hasUpperFinish ? round(v.upperFloor || 0) : 0
```

### 4.3 סכומי קבוצות (1662-1664)
```
sumItems(items) = round(Σ (v[item.id] || 0))
mandatoryTotal  = sumItems(mandatoryItems)
upgradesTotal   = sumItems(upgradeItems)
```

### 4.4 הצמדה ובלת"מ (1667-1672)
```
indexPct  = v.indexation
bufferPct = v.buffer
indexationCost       = round((seniorityCost + upperFloorCost) * indexPct / 100)
subtotalBeforeBuffer = seniorityCost + upperFloorCost + mandatoryTotal + upgradesTotal + indexationCost
bufferCost           = round(subtotalBeforeBuffer * bufferPct / 100)
riskTotal            = indexationCost + bufferCost
```
ההצמדה מחושבת רק על ותק + קומה א'. הבלת"מ מחושב על הכול כולל ההצמדה.

### 4.5 סה"כ (1674)
```
grandTotal = seniorityCost + upperFloorCost + mandatoryTotal + upgradesTotal + riskTotal
```

### 4.6 גרף התפלגות (1776-1781)
רוחב כל מקטע = `(רכיב / grandTotal) * 100` באחוזים, ללא עיגול. אם `grandTotal <= 0` כל המקטעים `0%`. מחושב ב-`recalculateAll`, לא ב-`computeBudget`.

### 4.7 פיצול לסלים (1678-1681)
```
housingEligibleUpgrades = sumItems(upgradeItems שבהם basket === 1)
outsideUpgrades         = upgradesTotal - housingEligibleUpgrades
basket1Total            = seniorityCost + upperFloorCost + housingEligibleUpgrades
basket2Total            = mandatoryTotal + outsideUpgrades + riskTotal
```
`basket1Total + basket2Total = grandTotal` תמיד, כי `outsideUpgrades` מחושב כהפרש. פריט שדרוג בלי `basket: 1` נכנס לסל 2. כל ה-`riskTotal` (כולל ההצמדה על רכיבי סל 1) נמצא בסל 2.
בתצורה הנוכחית: סל 1 = `tiling_bath` + `aluminum` + `tenant_changes`. סל 2 = `carpentry` + `electric` + `appliances_move` + `pro_guidance`.

### 4.8 הון עצמי ומימון (1684-1702)
```
equity     = round(v.equity)
loanYears  = v.years
annualRate = v.rate

b1RequiredEquity = round(basket1Total * B1_MIN_EQUITY_PCT / 100)
maxHousingLoan   = max(0, basket1Total - b1RequiredEquity)

equityToB1Min      = min(equity, b1RequiredEquity)
b1EquityShortfall  = max(0, b1RequiredEquity - equity)
remainingAfterB1   = max(0, equity - b1RequiredEquity)

equityToB2         = min(remainingAfterB1, basket2Total)
b2Shortfall        = max(0, basket2Total - remainingAfterB1)
extraEquityAfterB2 = max(0, remainingAfterB1 - basket2Total)
extraAppliedToB1   = min(maxHousingLoan, extraEquityAfterB2)

housingLoanNeeded  = max(0, maxHousingLoan - extraEquityAfterB2)
gapLoanNeeded      = b1EquityShortfall + b2Shortfall
```
סדר כיסוי הכסף הפנוי: (1) 25% מסל 1, (2) סל 2, (3) עודף מקטין את המשכנתא.

### 4.9 שפיצר - `calculateMonthlyMortgage(principal, annualRatePercent, years)` (1627-1641)
```
אם principal <= 0: { monthly: 0, totalInterest: 0 }
monthlyRate = (annualRatePercent / 100) / 12
totalMonths = years * 12
אם monthlyRate === 0: { monthly: principal / totalMonths, totalInterest: 0 }
factor        = (1 + monthlyRate) ^ totalMonths
monthly       = principal * (monthlyRate * factor) / (factor - 1)
totalInterest = max(0, monthly * totalMonths - principal)
```
הפונקציה מחזירה ערכים לא מעוגלים. שימושים (1704-1711):
```
housingCalc      = calculateMonthlyMortgage(housingLoanNeeded, annualRate, loanYears)
gapCalc          = calculateMonthlyMortgage(gapLoanNeeded, SHORT_LOAN_RATE, SHORT_LOAN_YEARS)
housingMonthly   = round(housingCalc.monthly)
gapMonthly       = round(gapCalc.monthly)
combinedMonthly  = housingMonthly + gapMonthly
combinedInterest = round(housingCalc.totalInterest + gapCalc.totalInterest)
```
כל החזר חודשי מעוגל לפני החיבור, ולכן הסה"כ המוצג שווה תמיד לסכום שני הרכיבים המוצגים.

### 4.10 עומס מול הכנסה (1714-1716)
```
netIncome    = v.income
incomePct    = round(netIncome > 0 ? (combinedMonthly / netIncome) * 100 : 0)
incomeStatus = combinedMonthly === 0 ? 'none' : incomePct <= 30 ? 'ok' : incomePct <= 38 ? 'tight' : 'high'
```
הספים נבדקים מול האחוז המעוגל, אותו ערך שמוצג למשתמש. רוחב הפס: `min(100, max(0, incomePct))` (1861).

### 4.11 כללי עיגול
- קלט: כל ערך פרמטר מוגבל לטווח ומעוגל ל-0.01 ב-`clampToRange` (1161-1164) דרך `round2` (1121-1123).
- `Math.round` לשקל שלם על: `entitlement`, `seniorityCost`, `upperFloorCost`, `mandatoryTotal`, `upgradesTotal`, `housingEligibleUpgrades`, `indexationCost`, `bufferCost`, `equity`, `b1RequiredEquity`, `housingMonthly`, `gapMonthly`, `combinedInterest`. `incomePct` מעוגל לאחוז שלם.
- `formatNIS(num)` (1113-1115): `Math.round(num).toLocaleString('he-IL') + ' ₪'`.
- `formatYears(num)` (1117-1119): `num.toFixed(2)` ואז הסרת אפסים מיותרים והנקודה (`12` , `8.5`, `8.56`). משמש לשנים, לאחוזי הצמדה ובלת"מ, לתקופת המשכנתא ולערך שנכתב לשדות ההקלדה.

### 4.12 אובייקט התוצאות של `computeBudget` (1718-1725)

34 שדות: `seniorityYears`, `missingYears`, `entitlement`, `seniorityCost`, `upperFloorCost`, `mandatoryTotal`, `upgradesTotal`, `indexPct`, `bufferPct`, `indexationCost`, `bufferCost`, `riskTotal`, `grandTotal`, `basket1Total`, `basket2Total`, `equity`, `loanYears`, `annualRate`, `b1RequiredEquity`, `maxHousingLoan`, `equityToB1Min`, `b1EquityShortfall`, `equityToB2`, `b2Shortfall`, `extraAppliedToB1`, `housingLoanNeeded`, `gapLoanNeeded`, `housingMonthly`, `gapMonthly`, `combinedMonthly`, `combinedInterest`, `netIncome`, `incomePct`, `incomeStatus`.
`subtotalBeforeBuffer`, `remainingAfterB1`, `extraEquityAfterB2`, `housingEligibleUpgrades` ו-`outsideUpgrades` הם משתני ביניים ואינם מוחזרים.

### 4.13 הבדלים בין שכונות ומסלולים
- זכאות הוותק, `POINT_VALUE_NIS` ו-`BASE_HOUSE_VALUE` זהים בשתי השכונות.
- ההבדלים היחידים בחישוב: טווח וברירות המחדל של `upperFloor` (1.3), האם `upperFloorCost` מאופס (`hasUpperFinish`), וערכי התרחיש של 11 הפריטים לפי מפתח ההקשר `` `${neighborhood}_${mode}` `` (`getContextKey`, 1337-1339, וגם 1278).
- טווחי min/max/step של 11 הפריטים אינם משתנים לפי שכונה או מסלול.

### 4.14 דוגמת ברירת מחדל (נבדק בהרצה, תואם לערכים הסטטיים ב-HTML)
שונית, `full`, `realistic`, ותק 12, כסף פנוי 350,000, 20 שנה, 5.3%, הכנסה 22,000:
seniorityCost 489,600. upperFloorCost 335,000. mandatoryTotal 180,000. upgradesTotal 235,000. indexationCost 41,230. bufferCost 192,125. riskTotal 233,355. grandTotal 1,472,955. basket1 929,600. basket2 543,355. b1RequiredEquity 232,400. housingLoanNeeded 697,200. gapLoanNeeded 425,755.
החזרים: housingMonthly 4,718, gapMonthly 6,426, combinedMonthly 11,144, combinedInterest 549,020, incomePct 51, incomeStatus `high`.
הערכים הסטטיים ב-HTML זהים: משכנתא 4,718 (639), הלוואה 6,426 (649), סה"כ 11,144 (662, 187), ריבית 549,020 (667), 51% (688).

---

## 5. רכיבי פלט

עיצוב: "NIS" = `formatNIS` (שקל שלם, מפריד אלפים של `he-IL`, סיומת " ₪"). "Y" = `formatYears` (עד 2 ספרות אחרי הנקודה, בלי אפסים מיותרים).
לרוב הרכיבים יש טקסט סטטי התחלתי ב-HTML שנדרס בריצה הראשונה של `recalculateAll`.

### 5.1 סעיפי העלות (עמודה ימנית)

| id | מציג | מקור | עיצוב | שורת HTML | שורת JS |
|---|---|---|---|---|---|
| `out-seniority-cost` | עלות השלמת ותק | `seniorityCost` | NIS | 272 | 1750 |
| `out-entitlement` | שווי זכאות שנצברה | `entitlement` | NIS | 293 | 1751 |
| `out-missing-years` | שנות ותק חסרות | `missingYears` | Y | 297 | 1752 |
| `out-base-house` | בסיס בית (מעטפת) | `BASE_HOUSE_VALUE` | NIS | 301 | 1753 |
| `out-upper-floor` | עלות גמרים קומה א' | `upperFloorCost` | NIS | 321 | 1754 |
| `section2-active-mode-label` | שם המסלול הפעיל | `mode.label` | טקסט | 327 | 1406 |
| `upper-floor-min-label` | תווית מינימום | `` `בסיסי מאוד (${round(min/1000)} אש"ח)` `` | טקסט | 336 | 1515 |
| `upper-floor-max-label` | תווית מקסימום | `` `תלוי מכרז ושינויים (עד ${round(max/1000)} אש"ח)` `` | טקסט | 337 | 1516 |
| `upper-floor-note` | הערת שטח למסלול | `mode.upperFloor.note` | HTML | 340 | 1517 |
| `upper-floor-shell-notice` | הודעה במסלול ללא גמר | `mode.shellNotice` | HTML | 332 | 1521 |
| `out-mandatory-total` | סה"כ עלויות הכרחיות | `mandatoryTotal` | NIS | 355 | 1755 |
| `val-{id}` (11 רכיבים) | ערך הסעיף | `item.value` | NIS | - | 1484, 1745-1748 |
| `out-upgrades-total` | סה"כ שדרוגים | `upgradesTotal` | NIS | 373 | 1756 |
| `out-risk-total` | הצמדה + בלת"מ | `riskTotal` | NIS | 391 | 1762 |
| `val-indexation-pct` | אחוז הצמדה | `indexPct` | Y + `%` | 403 | 1758 |
| `out-indexation-cost` | עלות הצמדה | `indexationCost` | NIS | 404 | 1759 |
| `val-buffer-pct` | אחוז בלת"מ | `bufferPct` | Y + `%` | 423 | 1760 |
| `out-buffer-cost` | עלות בלת"מ | `bufferCost` | NIS | 424 | 1761 |

### 5.2 כותרות, סרגל נייד, כרטיס הסיכום וטקסטים קבועים

| id | מציג | מקור | עיצוב | שורת HTML | שורת JS |
|---|---|---|---|---|---|
| `mode-selector-title` | כותרת בורר המסלול | `` `בחירת מסלול בנייה - ${cfg.name}:` `` | טקסט | 219 | 1345 |
| `mode-tooltip-box` | הסבר על מסלול | `tooltipTitle`, `tooltipText` | HTML | 229 | 1410-1439 |
| `mobile-grand-total` | סה"כ (בתוך הסרגל הדביק `mobile-summary-bar`, שורה 179, מוסתר מ-`lg` ומעלה ובטאב ההשוואה) | `grandTotal` | NIS | 183 | 1767 |
| `mobile-monthly` | החזר חודשי (סרגל דביק) | `combinedMonthly` | NIS + " / חודש" | 187 | 1849 |
| `scenario-count` | מספר התרחישים השמורים (בכפתור הטאב) | `scenarios.length` | מספר | 200 | 1957, 2375 |
| `summary-neighborhood-label` | כותרת הסיכום | `` `אומדן כולל - ${cfg.name} (${shortLabel})` `` | טקסט | 460 | 1407 |
| `summary-seniority-badge` | תג ותק | `seniorityYears` | `ותק: Y שנים` | 461 | 1765 |
| `out-grand-total` | סה"כ עלות משוערת למשפחה | `grandTotal` | NIS | 466 | 1766 |
| `bar-seniority`, `bar-upper`, `bar-mandatory`, `bar-upgrades`, `bar-risk` | מקטעי גרף ההתפלגות | 4.6 | `style.width` באחוזים | 472-476 | 1776-1781 |
| `sum-seniority` | השלמת ותק לקיבוץ | `seniorityCost` | NIS | 486 | 1769 |
| `sum-upper` | גמרים קומה א' | `upperFloorCost` | NIS | 493 | 1770 |
| `sum-mandatory` | עלויות הכרחיות (חובה) | `mandatoryTotal` | NIS | 500 | 1771 |
| `sum-upgrades` | שדרוגים, נגרות וליווי | `upgradesTotal` | NIS | 507 | 1772 |
| `sum-risk` | הצמדה למדד + רזרבת בלת"ם | `riskTotal` | NIS | 514 | 1773 |
| `app-version` | מספר הגרסה בתחתית העמוד ("גרסה 2.0.1") | `APP_VERSION` | טקסט | 732 | 2360 |

**קבועים בטקסט סטטי - `fillConstantTexts()` (2342-2356).** כל רכיב עם המאפיין `data-const` מקבל באתחול את הערך מהקבוע. טקסט ה-HTML המקורי הוא רק ערך התחלתי.

| `data-const` | ערך | תוצאה כיום | שורות HTML |
|---|---|---|---|
| `maxYears` | `String(MAX_SENIORITY_YEARS)` | 20.16 | 268, 284, 305, 731 |
| `pointValue` | `POINT_VALUE_NIS.toLocaleString('en-US')` | 60,000 | 268, 731 |
| `baseHouseMillions` | `(BASE_HOUSE_VALUE / 1000000).toFixed(1)` | 1.2 | 305 |
| `b1Pct` | `String(B1_MIN_EQUITY_PCT)` | 25 | 601, 631 |
| `b1LoanPct` | `String(100 - B1_MIN_EQUITY_PCT)` | 75 | 601 |
| `shortYears` | `String(SHORT_LOAN_YEARS)` | 7 | 646 |
| `shortRate` | `String(SHORT_LOAN_RATE)` | 7 | 646 |

מפתח `data-const` שאינו ברשימה נשאר עם הטקסט המקורי (2354).

### 5.3 מימון

| id | מציג | מקור | עיצוב | שורת HTML | שורת JS |
|---|---|---|---|---|---|
| `out-basket1` | סל 1: למשכנתא | `basket1Total` | NIS | 556 | 1783 |
| `out-basket2` | סל 2: מחוץ למשכנתא | `basket2Total` | NIS | 566 | 1784 |
| `out-baskets-check` | שורת בדיקה | `basket1Total + basket2Total` | `סל 1 + סל 2 = NIS (זהה לסה"כ העלות המשוערת)` | 572-574 | 1785-1786 |
| `val-equity` | כסף פנוי | `equity` | NIS | 580 | 1788 |
| `val-b1-equity-pct` | אחוז הון עצמי מינימלי | `B1_MIN_EQUITY_PCT` | `25%` | 596 | 1789 |
| `out-b1-required-equity` | הון עצמי מינימלי לסל 1 | `b1RequiredEquity` | NIS | 597 | 1790 |
| `val-years` | תקופת המשכנתא | `loanYears` | `Y שנה` | 610 | 1791 |
| `val-rate` | ריבית משכנתא | `annualRate` | `toFixed(2)`, הסרת אפס אחרון אחד, + `%` (5.3 -> "5.3%", 5 -> "5.0%", 5.25 -> "5.25%") | 617 | 1792 |
| `out-equity-allocation` | חלוקת הכסף הפנוי | `equity`, `equityToB1Min`, `equityToB2`, `extraAppliedToB1`, `b1EquityShortfall` | HTML, 3 נוסחים (סעיף 6.4) | 625-627 | 1795-1805 |
| `b1-shortfall-row` + `out-b1-shortfall` | התראת חוסר למינימום סל 1 | `b1EquityShortfall` | NIS, השורה מוסתרת כשאין חוסר | 629-632 | 1808-1814 |
| `out-housing-loan` | סכום המשכנתא | `housingLoanNeeded` | NIS | 637 | 1816 |
| `out-housing-monthly` | החזר חודשי משכנתא | `housingMonthly` | NIS + " / חודש" | 639 | 1817 |
| `gap-loan-row` | שורת ההלוואה הקצרה | מוצגת כש-`gapLoanNeeded > 0` | - | 642 | 1819-1823, 1836 |
| `gap-loan-title` | כותרת ההלוואה | 2 נוסחים (6.4) | טקסט | 644 | 1828, 1831 |
| `gap-loan-desc` + `out-gap-loan` | סכום ההלוואה | `gapLoanNeeded` (ופירוק לסל 1 / סל 2 כשיש חוסר), עם `SHORT_LOAN_YEARS` ו-`SHORT_LOAN_RATE` | HTML. `out-gap-loan` נוצר מחדש בכל פעם דרך `innerHTML` | 645-647 | 1829, 1832 |
| `out-gap-monthly` | החזר חודשי הלוואה | `gapMonthly` | NIS + " / חודש" | 649 | 1834 |
| `gap-covered-row` + `out-equity-leftover` | הודעת "מכוסה" | מוצגת כש-`gapLoanNeeded === 0`, 3 נוסחים (6.4) | טקסט | 652-655 | 1836-1845 |
| `out-monthly-payment` | החזר חודשי לבנק (משכנתא+הלוואה) | `combinedMonthly` | NIS | 662 | 1848 |
| `out-total-interest` | סך הריבית לבנק | `combinedInterest` | NIS | 667 | 1850 |
| `val-income` | הכנסה חודשית נטו | `netIncome` | NIS | 675 | 1853 |
| `out-income-pct` | אחוז מההכנסה | `incomePct` | מספר שלם + `%` (לא מוגבל ל-100) | 688 | 1860 |
| `out-income-bar` | פס עומס | `incomePct` | `style.width`, מוגבל 0-100 | 691 | 1861 |
| `out-income-status` + `income-status-box` | טקסט וצבע מצב | `incomeStatus` (6.4) | טקסט + מחלקות צבע | 685, 693 | 1863-1880 |
| `financing-warning-note` | הערה ואזהרות מימון | 6.5 | HTML | 699 | 1882-1888 |
| `toast` + `toast-msg` | הודעות (העתקה, שמירת תרחיש, ייצוא, טעינה) | `showToast(message)` | טקסט, 3 שניות | 141-146 | 2255-2264 |

### 5.4 טקסט ההעתקה לווטסאפ - `copySummary()` (2281-2340)
נבנה מקריאת הטקסטים שכבר מוצגים ב-DOM (לא מחישוב מחדש): `sum-*`, `out-grand-total`, `out-basket1`, `out-basket2`, `out-b1-required-equity`, `out-housing-loan`, `out-monthly-payment`, `out-income-pct`, ובתנאי גם `out-b1-shortfall` ו-`out-gap-loan`. הוותק, אחוז ההצמדה ואחוז הבלת"מ נקראים מ-`paramValues` ומעוצבים ב-`formatYears` (2284, 2295-2296).
התבנית בשורות 2309-2322. הכותרת משתמשת ב-`mode.label` (לא `shortLabel`). `MAX_SENIORITY_YEARS`, `B1_MIN_EQUITY_PCT`, `SHORT_LOAN_YEARS` ו-`SHORT_LOAN_RATE` נגזרים מהקבועים (2306, 2310, 2319).
העתקה: `navigator.clipboard.writeText` בהקשר מאובטח (2325-2326), אחרת `fallbackCopyText` עם `document.execCommand('copy')` (2266-2279).
הודעות toast: "סיכום התקציב הועתק! ניתן להדביק בווטסאפ", "לא ניתן להעתיק אוטומטית בדפדפן זה", "אירעה שגיאה בהעתקה".

---

## 6. התנהגות מותנית ומצבים

### 6.1 החלפת שכונה - `setNeighborhood(id)` (1532-1540)
1. id לא מוכר: יוצא בלי לעשות דבר (1533).
2. `selectedModeId` חוזר ל-`defaultMode` של השכונה (`'full'` בשתיהן).
3. `activeTooltipModeId = null`.
4. `updateNeighborhoodButtons()` (1525-1530) מחליף את מחלקות `btn-shunit` / `btn-hayam`.
5. `renderNeighborhoodAndModes()`.
6. `applyContextChange()` (6.2).

### 6.2 החלפת מסלול והחלת הקשר חדש

`setBuildMode(modeId)` (1542-1550): בודק שהמסלול קיים בשכונה (אחרת יוצא), מאפס הסבר נעוץ, מרנדר מחדש וקורא ל-`applyContextChange()`.

`applyContextChange()` (1557-1580):
- **תרחיש פעיל** (`currentPreset` אינו `null`): `applyPreset(currentPreset, true)` - כל 11 הסעיפים, קומה א', ההצמדה והבלת"מ מקבלים את ערכי התרחיש בהקשר החדש.
- **אחרי כיוון ידני** (`currentPreset === null`):
  - `syncUpperFloorSection(lastPresetLevel)` קובע את קומה א' לערך התרחיש האחרון במסלול החדש. אם `upperFloorEdited`, הערך הקודם מוחזר אחרי הגבלה לטווח החדש (1563-1565).
  - סעיף עם `userEdited` שומר על ערכו (אחרי הגבלה לטווח). כל סעיף אחר מקבל את ערך `lastPresetLevel` בהקשר החדש (1568-1575).
  - ההצמדה, הבלת"מ ושאר הפרמטרים לא משתנים. `currentPreset` נשאר `null`.
  - 11 הסליידרים נבנים מחדש, כל הפקדים מסונכרנים, ומחושב מחדש.

דוגמה (נבדק בהרצה): שונית `full` `realistic`, ואז `kitchen` = 100000, `upperFloor` = 400000, `indexation` = 7.77. מעבר לשכונת הים: `kitchen` נשאר 100000, `upperFloor` הופך ל-390000 (המקסימום של `hayam.full`), `indexation` נשאר 7.77, ושאר הסעיפים מקבלים את ערכי `hayam_full.realistic`. `edited` = `['kitchen', 'upperFloor']`, `preset` = `null`.

`syncUpperFloorSection(presetLevel)` (1499-1523):
- `hasUpperFinish: true` - `upper-floor-controls` מוצג, `upper-floor-shell-notice` מוסתר, `min` / `max` של הסליידר מתעדכנים, `paramValues.upperFloor` נקבע לערך התרחיש (`presetLevel || 'realistic'`), תוויות והערה מתעדכנות.
- `hasUpperFinish: false` (`shunit.shell`, `hayam.none`) - הפקדים מוסתרים ומוצגת `shellNotice`. `paramValues.upperFloor` וטווח הסליידר לא משתנים, ו-`computeBudget` מחזיר `upperFloorCost = 0`.

`renderNeighborhoodAndModes()` (1341-1408): רשת כרטיסי המסלול היא `sm:grid-cols-3` כשיש בדיוק 3 מסלולים, אחרת `sm:grid-cols-2` (1348-1350).

### 6.3 תרחישי בסיס - `applyPreset(level, reRenderItems = false)` (1597-1622)
- `level` שאינו ב-`PRESET_LEVELS`: יוצא בלי לעשות דבר (1598).
- מסמן את כפתור התרחיש (`setActivePresetButton`, 1582-1591), קובע `lastPresetLevel = level`, מאפס `upperFloorEdited`, קורא ל-`syncUpperFloorSection(level)`.
- לכל פריט: `item.value = presetsByContext[ctxKey][level]` ו-`item.userEdited = false`. אם המפתח חסר נופלים ל-`shunit_full` (1607).
- `reRenderItems = true` (אתחול, החלפת שכונה/מסלול, `BudgetAPI.applyPreset`): בונה מחדש את 11 הסליידרים. `false` (לחיצה על כפתור תרחיש): הערכים מתעדכנים במקום דרך `syncAllControls`.
- קובע `indexation` ל-3 / 5 / 6.5 ו-`buffer` ל-10 / 15 / 15 (1617-1618).
- אינו משנה: ותק, כסף פנוי, תקופה, ריבית, הכנסה.

`clearActivePresets()` (1593-1595): `setActivePresetButton(null)` - `currentPreset = null` וביטול הסימון בכל כפתורי התרחיש. נקרא מ-`setParam` לכל פרמטר עם `clearsPreset` (1212): 11 הסעיפים, `upperFloor`, `indexation`, `buffer`. הוותק ופרמטרי המימון (`seniority`, `equity`, `years`, `rate`, `income`) אינם מבטלים תרחיש.

### 6.4 נוסחים מותנים במימון

`out-equity-allocation` (1796-1805):
- `b1EquityShortfall > 0`: "כל הסכום (X) מוקדש להון העצמי של סל 1, ועדיין חסרים Y • לסל 2 נשארים 0 ₪."
- אחרת אם `extraAppliedToB1 > 0`: "X למינימום סל 1 ← Y לסל 2 ← עודף Z להקטנת המשכנתא."
- אחרת: "X למינימום סל 1 ← Y לסל 2."

הלוואת פער (1821-1846):
- `gapLoanNeeded > 0` ו-`b1EquityShortfall > 0`: כותרת "הלוואה רגילה וקצרה (פער כולל: סל 1 + סל 2)", עם פירוק הסכום לסל 1 ולסל 2.
- `gapLoanNeeded > 0` בלי חוסר בסל 1: כותרת "הלוואה רגילה וקצרה (פער לסל 2)".
- `gapLoanNeeded === 0`: `gap-loan-row` מוסתר, `gap-covered-row` מוצג, עם אחד מ-3: `housingLoanNeeded === 0` - "העודף מכסה גם את כל המשכנתא (אין צורך במשכנתא או בהלוואה כלל)." / `extraAppliedToB1 > 0` - "העודף (X) מקטין עוד את המשכנתא. אין צורך בהלוואה נוספת." / אחרת - "אין צורך בהלוואה נוספת."

מצב עומס מול הכנסה - `incomeStatus` (1716), טקסט מ-`INCOME_STATUS_TEXT` (1898-1903), צבע ב-1863-1879:

| `incomeStatus` | תנאי (לפי הסדר) | צבע | טקסט |
|---|---|---|---|
| `none` | `combinedMonthly === 0` | emerald | אין צורך במשכנתא או בהלוואה - העסקה מכוסה מהכסף הפנוי. |
| `ok` | `incomePct <= 30` | emerald | עומס סביר ביחס להכנסה. |
| `tight` | `incomePct <= 38` | amber | לחוץ - יישאר פחות מרווח נשימה להוצאות שוטפות. |
| `high` | אחרת | rose | גבוה מאוד - שווה לבדוק בזהירות אם זה לא כבד מדי. |

### 6.5 אזהרות ב-`financing-warning-note` (1882-1888)
- `b1EquityShortfall > 0`: "אזהרה תזרימית: הכסף הפנוי לא מספיק כרגע אפילו להון העצמי המינימלי של 25% מסל 1 (חסרים X)..." (האחוז מ-`B1_MIN_EQUITY_PCT`).
- אחרת אם `equity < 100000 && grandTotal > equity`: "שימו לב: בלי כסף פנוי מספק בצד, קשה מאוד לקבל אישור למשכנתא..."
- תמיד בסוף: "חשוב לדעת: הבנק לא נותן מראש כסף לרזרבת בלת"ם..."

### 6.6 ולידציה והגבלות
- כל שינוי ערך עובר ב-`setParam` (2.4): הגבלה לטווח ועיגול ל-0.01.
- שדה הקלדה (נבדק בהרצה): הקלדת 25.678 ב-`num-seniority` קובעת מיד ותק 20.16, השדה ממשיך להציג "25.678" עד היציאה ממנו ואז מציג "20.16". הקלדת 8.555 קובעת 8.56. שדה ריק או לא מספרי קובע את ה-`min` של הטווח.
- מה-API: `BudgetAPI.set` / `setMany` זורקים שגיאה על מפתח לא מוכר או ערך לא סופי (1202, 1205, 2188-2189).
- מצב ממקור חיצוני (קובץ, `localStorage`, `setState`) עובר `normalizeState` (3.5).
- פס ההכנסה מוגבל ל-0-100 (1861). האחוז המוצג אינו מוגבל.
- `calculateMonthlyMortgage` מחזיר 0 עבור קרן לא חיובית (1628).

### 6.7 הסברי מסלול (tooltip) (1410-1461, 2405-2409)
- ריחוף על "?" מציג תצוגה מקדימה רק אם אין הסבר נעוץ. עזיבה מסתירה.
- לחיצה על "?" נועצת או משחררת. הסבר נעוץ מקבל כפתור "✕".
- לחיצה בכל מקום במסמך מחוץ ל-`#mode-tooltip-box` סוגרת הסבר נעוץ.
- החלפת שכונה או מסלול, וגם `setState`, מאפסים את ההסבר.

### 6.8 טאבים - `showTab(name)` (1907-1918)
`'compare'` מסתיר את `tab-calculator` (213-707), מציג את `tab-compare` (710-727), מסתיר את הסרגל הדביק הנייד `mobile-summary-bar` (1916, כי הוא מציג את מצב המחשבון ולא את ההשוואה) וקורא ל-`renderCompare()`. כל ערך אחר מציג את המחשבון ואת הסרגל. הכותרת העליונה (כולל בורר השכונה), סרגל הטאבים והכותרת התחתונה נמצאים מחוץ לשני הטאבים ומוצגים תמיד, כך שלחיצה על בורר השכונה בזמן ההשוואה משנה את המחשבון המוסתר.

---

## 7. תלויות חיצוניות והתנהגות ממשק לא מובנת מאליה

### 7.1 תלויות

| משאב | כתובת | שורה |
|---|---|---|
| Tailwind CSS (Play CDN, ללא נעילת גרסה, ללא SRI) | `https://cdn.tailwindcss.com` | 8 |
| preconnect | `https://fonts.googleapis.com`, `https://fonts.gstatic.com` (crossorigin) | 10-11 |
| Google Fonts: Heebo (300, 400, 500, 600, 700, 801), Inter (500, 600, 700), `display=swap` | `https://fonts.googleapis.com/css2?family=Heebo:wght@300;400;500;600;700;801&family=Inter:wght@500;600;700&display=swap` | 12 |

אין ספריות JS נוספות, אין קריאות רשת, אין שרת.

`tailwind.config` (14-32): `fontFamily.sans = ['Heebo', 'Inter', 'sans-serif']`, `fontFamily.num = ['Inter', 'Heebo', 'sans-serif']`, `colors.navy = { 901: '#0F172A', 801: '#1E293B', 700: '#334155' }`.

APIs של הדפדפן: `navigator.clipboard`, `window.isSecureContext`, `document.execCommand('copy')`, `window.print()`, `Number.prototype.toLocaleString('he-IL')`, `localStorage`, `Blob`, `URL.createObjectURL` / `revokeObjectURL`, `FileReader`, `window.prompt`, `window.confirm`.

### 7.2 התנהגות ממשק
- **לחיצה על פס הסליידר חסומה** (47-60): `input[type="range"]` מקבל `pointer-events: none` ו-`touch-action: pan-y`. רק הידית (`::-webkit-slider-thumb`, `::-moz-range-thumb`) מקבלת `pointer-events: auto` ו-`touch-action: none` (62-98). רק גרירת הידית משנה ערך, ומגע על הפס גולל את העמוד. הקוד לא חוסם מקלדת.
- ערך מדויק (עד 0.01) מוזן בשדה ההקלדה שמתחת לכל סליידר (2.3).
- ידית: 26px, רקע `#0F172A`, מסגרת לבנה 3px. ב-hover/active: `scale(1.12)` ורקע `#0369A1`. למחלקה `amber-slider` ידית `#B45309` (110-115).
- המחלקה `.tabular-nums` הוגדרה מחדש ב-CSS כדי להחליף גם את הגופן ל-Inter (42-45).
- `html lang="he" dir="rtl"` (2).
- סרגל סיכום דביק עליון (`mobile-summary-bar`) מוצג רק מתחת ל-`lg` (`lg:hidden`, שורה 179), ורק בטאב המחשבון (1916). לפי ההערה בשורה 178 זה נועד למנוע התנגשות עם ה-badge של Netlify.
- העמודה השמאלית דביקה בדסקטופ (`lg:sticky lg:top-6`, שורה 455).
- הדפסה (125-135): `.no-print` מוסתר (בורר שכונה, סרגל נייד, סרגל הטאבים והתרחישים, תרחישי בסיס, כפתורי פעולה, מעבר מהיר, כפתורי "?", שדות ההקלדה שנוצרו ב-JS, כפתורי התרחיש בטבלת ההשוואה), רקע לבן, `.print-break-avoid` מונע שבירת כרטיס. מודפס הטאב שמוצג באותו רגע.
- אנימציה `fadeSlideIn` 0.18s לתיבת ההסבר (117-123).
- כרטיסי המסלול הם `div` עם `role="button"` ו-`tabindex="0"`, מגיבים ל-Enter ולרווח (1356-1364).
- אתחול (2412-2416): `initApp` רץ ב-`DOMContentLoaded` או מיד אם המסמך כבר נטען. `initApp` (2358-2410), לפי הסדר: `fillConstantTexts()`, כתיבת `APP_VERSION` ל-`app-version`, קריאת ברירות המחדל מה-HTML אל `paramValues`, `renderNeighborhoodAndModes()`, `bindParamControls` ל-8 הפרמטרים הסטטיים, `applyPreset('realistic', true)`, `loadPersistedScenarios()`, עדכון `scenario-count`, ורישום מאזינים (קובץ טעינה, Enter בשם התרחיש, כפתורי טבלת ההשוואה, `resize` של החלון לרמז הגלילה, סגירת הסבר נעוץ).

---

## 8. נקודות שבירות / דברים לשים לב אליהם בהמשך פיתוח

כל פריט כאן נבדק מול המקור הנוכחי. פריטים שתוקנו מאז הגרסה הקודמת של המסמך הוסרו (ראו 8.8).

### 8.1 ערכים כפולים ב-HTML וב-JS
1. **כל ערכי הפלט ההתחלתיים כתובים ב-HTML** (183, 187, 272, 293, 297, 301, 321, 355, 373, 391, 404, 424, 466, 472-476, 486-514, 556, 566, 573, 597, 626, 637, 639, 646, 649, 662, 667, 688, 691) ונדרסים מיד. כך גם טקסטי ה-`data-const` (268, 284, 305, 601, 631, 646, 731) ו-`max="20.16"` (282, 288), שנכתבים מחדש מהקבועים באתחול. אם JS נכשל הם נשארים מוצגים כאילו הם תוצאה. כרגע כולם תואמים לחישוב ברירת המחדל (4.14), אבל שינוי קבוע או תרחיש לא יעדכן אותם.
2. **ברירות מחדל כפולות**: הליטרל של `paramValues` (848) מול מאפייני `value` ב-HTML (282, 288, 339, 407, 427, 583, 612, 619, 678) - ה-HTML גובר (2364-2368). `value` של `slider-upper-floor`, `slider-indexation`, `slider-buffer` ב-HTML מול `presets` (774), `INDEX_PRESETS` ו-`BUFFER_PRESETS` (859-860) - התרחיש גובר (2372). `item.value` במערכים (למשל 890, 911) מול `presetsByContext.shunit_full.realistic`. `step` הוותק `0.16` כתוב גם ב-HTML (288) וגם ב-`getParamRange` (1151).
3. **תווית המקסימום של קומה א' שונה בין HTML ל-JS**: ב-HTML "תלוי מכרז קבלן וגודל קומה (עד 430 אש"ח)" (337), ב-JS "תלוי מכרז ושינויים (עד ...)" (1516).
4. **תיאורי הסלים כתובים ידנית** ב-HTML (558, 568), בהערה (966) ובטקסט ההעתקה (2314, 2315), ואינם נגזרים ממאפיין `basket` של הפריטים. שינוי `basket` של פריט לא יעדכן אותם.

### 8.2 עיגול ועיצוב
5. **`val-rate` מעוצב אחרת משאר הערכים** (1792): ריבית 5 מוצגת "5.0%" במחשבון, ואילו בטאב ההשוואה אותו ערך מוצג "5%" דרך `formatYears` (2019, 2089). נבדק בהרצה.
6. **סעיפים עם אגורות לא מסתכמים לסה"כ המוצג**: כל `val-{id}` מעוגל בנפרד (1747), והסה"כ מעוגל אחרי החיבור (1662). נבדק בהרצה: ארבעה סעיפי חובה שכל אחד מסתיים ב-`.5` מוצגים 70,001 + 55,001 + 35,001 + 20,001, והסה"כ המוצג הוא 180,002. באותו אופן `equity` ו-`upperFloor` נשמרים ברזולוציית 0.01 אבל נכנסים לחישוב מעוגלים לשקל (1684, 1659).
7. **תקופת משכנתא לא שלמה**: `years` מקבל כל ערך ברזולוציית 0.01 בין 10 ל-25, ו-`totalMonths = years * 12` (1630) אינו בהכרח שלם. נבדק בהרצה: 12.34 מוצג "12.34 שנה" והחישוב רץ על 148.08 חודשים.

### 8.3 שדות ההקלדה וסליידרים
8. **שדה ריק קובע את המינימום**: מחיקת תוכן שדה הקלדה (או ערך לא מספרי) קובעת את הפרמטר ל-`min` של הטווח (1204-1207, 1238), מסמנת את הסעיף כ-`userEdited` ומבטלת את התרחיש הפעיל. ביציאה מהשדה מוצג המינימום (1240). נבדק בהרצה: ריקון `num-kitchen` קובע 35000, `preset` הופך ל-`null`.
9. **כל קריאה ל-`setParam` נחשבת כיוון ידני**, גם אם הערך לא השתנה (1210-1212). נבדק בהרצה: `BudgetAPI.set('kitchen', 70000)` כשהערך כבר 70000 מבטל את התרחיש הפעיל ומוסיף את `kitchen` ל-`edited`.
10. **הסליידר לא מייצג ערכים שאינם כפולת ה-`step`**: הידית מוצבת בצעד הקרוב והערך השמור נשאר מדויק (נבדק בהרצה: 8.56 שמור, הסליידר ב-8.64). הזזת הידית אחר כך כותבת כפולת צעד. קוד שקורא את `slider.value` במקום `getParam` יקבל ערך שגוי.

### 8.4 התנהגות שעלולה להפתיע
11. **לחיצה על תרחיש דורסת גם הצמדה ובלת"מ** (1617-1618), לא רק את סעיפי העלות. כך גם החלפת שכונה או מסלול בזמן שתרחיש פעיל (1558-1560).
12. **כל `riskTotal` משויך לסל 2** (1681), כולל ההצמדה שמחושבת על רכיבי סל 1 (1669). ההצמדה לא כוללת את שדרוגי סל 1 (`tiling_bath`, `aluminum`, `tenant_changes`). לא ברור מהקוד אם זו כוונה.
13. **ל-`mandatoryItems` אין `basket`**: הם תמיד בסל 2 (1681). הוספת `basket: 1` לסעיף חובה לא תשפיע, כי הסינון נעשה רק על `upgradeItems` (1678).
14. **תווית האמצע של סליידר ההכנסה** "27,000 ₪" (681) אינה אמצע הטווח 10,000-45,000 (27,500, מחושב). תווית "15%" באמצע סליידר הבלת"מ (430) אינה אמצע הטווח 5-20.
15. **טווחי min/max של הפריטים קבועים לכל ההקשרים** (למשל 887-888), בעוד ערכי התרחיש משתנים לפי הקשר. `applyPreset` (1608) ו-`applyContextChange` (1573) כותבים את ערך התרחיש ל-`item.value` בלי `clampToRange`, כך שערך תרחיש חדש מחוץ לטווח ישמש בחישוב כמו שהוא בזמן שהסליידר יציג את קצה הטווח.
16. **`upperFloor` במסלולים ללא גמר נושא ערך ישן**: ב-`shunit.shell` וב-`hayam.none` הערך ב-`paramValues.upperFloor` נשאר מהמסלול הקודם (1518-1522). הוא מופיע ב-`getState()`, בקובץ הייצוא ובשורת "גמרים קומה א'" שבחלק "הגדרות התרחיש" של טאב ההשוואה (2088-2091), בזמן שהעלות בפועל היא 0. נבדק בהרצה: תרחיש `shell` מציג שם 335,000 ₪ ובשורת התוצאות 0 ₪. הטווח במסלולים אלה הוא 0 עד ה-`max` הנוכחי של הסליידר ב-DOM (1156), כלומר תלוי במסלול שבו ביקרו קודם. `set('upperFloor', ...)` במסלול כזה מבטל תרחיש ומסמן `edited` בלי להשפיע על התוצאה.
17. **`normalizeState` משלים ערכים חסרים מהמצב החי**: `seniority`, `equity`, `years`, `rate`, `income` (ו-`upperFloor` במסלול ללא גמר) שחסרים בקלט נלקחים מהמחשבון כפי שהוא באותו רגע (1283, 1287). לכן `BudgetAPI.compute(state)` וטעינת קובץ עם מצב חלקי אינם תלויים רק בקלט (נבדק בהרצה: אותה קריאה ל-`compute({ neighborhood: 'hayam' })` מחזירה ותק 3 ואחר כך 15). בנוסף, לא נבדק ש-`preset` תואם ל-`values` (1305): מצב עם `preset: 'minimal'` וערכים אחרים מתקבל, וכפתור התרחיש מסומן כפעיל (נבדק בהרצה).

### 8.5 תרחישים, אחסון וקבצים
18. **תרחיש שמור אחד לא תקין מוחק את כולם**: `loadPersistedScenarios` (1928-1935) קורא ל-`sanitizeScenarios`, שזורק שגיאה על תרחיש עם שכונה או מסלול לא מוכרים, וה-`catch` קובע `scenarios = []`. ה-`localStorage` עצמו נדרס בשינוי הבא ברשימה (1956). נבדק בהרצה: 3 תרחישים שמורים שאחד מהם לא תקין נטענים כ-0, ושמירת תרחיש חדש משאירה באחסון 1. רלוונטי במיוחד אם ישונו מזהי שכונות או מסלולים ב-`NEIGHBORHOOD_CONFIG`.
19. **טעינה מקובץ מחליפה את כל הרשימה בלי אישור** (2147). קובץ בלי `scenarios` מרוקן את הרשימה (`data.scenarios || []`, 2145; נבדק בהרצה). קובץ בלי `current` לא משנה את המחשבון. `formatVersion` נבדק רק כ"מספר שאינו גדול מ-1" (2144), ו-`appVersion` לא נבדק כלל.
20. **המצב הנוכחי של המחשבון לא נשמר**: רק רשימת התרחישים נשמרת ב-`localStorage`. רענון מחזיר את המחשבון לשונית / `full` / `realistic` (נבדק בהרצה). אין פרמטרים ב-URL. כשל כתיבה ל-`localStorage` נבלע בשקט (1923-1925), והתרחישים נשארים בזיכרון עד רענון.

### 8.6 קוד מת או לא בשימוש
21. `colors.navy` ו-`fontFamily.num` ב-`tailwind.config` (20, 23-27) - אין שימוש במחלקות `navy` או `font-num` בקובץ.
22. ה-ids `upper-floor-heading` (316), `upper-floor-subheading` (317), `mandatory-subtitle` (351) אינם נקראים מ-JS. הכותרת "גמרים לקומה א' (מתקבלת כמעטפת)" נשארת גם במסלולים ללא גמר.
23. `id` של שכונה ב-`NEIGHBORHOOD_CONFIG` (759, 791) אינו נקרא בשום מקום.
24. ענף `monthlyRate === 0` (1632-1634) לא ניתן להגעה: מינימום הריבית 4.0 (619) נאכף ב-`clampToRange`, ו-`SHORT_LOAN_RATE` הוא 7.0.
25. הענף `grandTotal > 0 ? ... : '0%'` (1776) ו-`netIncome > 0 ? ... : 0` (1715) לא ניתנים להגעה: סכום המינימום של סעיפי החובה חיובי (מינימום מטבח 35000), ומינימום ההכנסה 10000 (678) נאכף ב-`clampToRange`.
26. הגיבוי `|| item.presetsByContext.shunit_full` כתוב בשלושה מקומות (1278, 1572, 1607) ולא מופעל בתצורה הנוכחית - לכל פריט יש את כל 5 המפתחות. אם יתווסף מסלול חדש בלי מפתח, הוא יקבל בשקט את ערכי השונית.

### 8.7 תשתית
27. **Tailwind נטען מ-Play CDN** (8) בלי גרסה נעולה ובלי SRI. העיצוב כולו תלוי בזמינות ה-CDN ובגרסה שהוא מגיש. כשה-CDN חסום, הסקריפט בשורה 15 זורק `tailwind is not defined` (נבדק בהרצה). סקריפט היישום נפרד וממשיך לרוץ, בלי עיצוב.
28. **שגיאות חישוב נבלעות**: `recalculateAll` עטוף ב-`try/catch` שכותב רק ל-console (1893-1895). במקרה של שגיאה המסך נשאר עם ערכים חלקיים או ישנים בלי הודעה למשתמש, ו-`lastResults` עלול להיות ישן. גם שגיאה במאזין `onChange` נכתבת רק ל-console (1891).
29. **HTML מוזרק דרך `innerHTML`** ממחרוזות התצורה (`label`, `badge`, `tooltipTitle`, `tooltipText`, `title`, `desc`, `sizeNote`, `note`, `shellNotice` - שורות 1370-1386, 1425-1438, 1476-1492, 1517, 1521). כרגע כל המחרוזות קבועות בקוד. אם התצורה תגיע ממקור חיצוני יידרש חיטוי. שמות תרחישים (קלט משתמש וקובץ) כן עוברים `escapeHtml` בטבלת ההשוואה (2045, 2047, 2052), וה-toast נכתב ב-`textContent` (2257).

### 8.8 פריטים שתוקנו והוסרו מהרשימה
- 20.16, 60,000, "7 שנים, 7%" ו-"25%" בטקסט סטטי: מתמלאים מהקבועים דרך `data-const` (5.2) או נגזרים מהקבועים ב-JS.
- אי התאמה של הערכים הסטטיים לחישוב (11,144 מול 11,143, ריבית): ההחזרים מעוגלים לפני החיבור (1708-1711).
- סף ההכנסה מול אחוז לא מעוגל: הספים נבדקים מול האחוז המעוגל (1715-1716).
- עיצוב שנים לא אחיד: `formatYears` בכל המקומות.
- `step` שונה בין שדה הוותק לסליידר, ושדה שלא מתוקן אחרי הגבלה: הערך נשמר ב-`paramValues`, והשדה מתוקן ביציאה ממנו (1240).
- החלפת שכונה או מסלול שדרסה כיוון ידני: `applyContextChange` (6.2).
- שיוך סלים לפי מחרוזות id: מאפיין `basket`, והסל השני מחושב כהפרש (1678-1681).
- ערכי גיבוי `|| 20`, `|| 5.3`, `|| 22000`: הוסרו, הערכים מגיעים מ-`paramValues`.

---

## 9. תרחישים וטאב ההשוואה

### 9.1 מבנה תרחיש ואחסון
תרחיש: `{ id, name, state }`.
- `id`: `` `sc_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}` `` (`newScenarioId`, 1951-1953).
- `name`: עד 40 תווים אחרי `trim`. שם ריק מקבל `` `תרחיש ${N}` `` (1962).
- `state`: אובייקט מצב מלא (3.4), צילום של `getState()` ברגע השמירה.

הרשימה `scenarios` (866) נשמרת ב-`localStorage` תחת `STORAGE_KEY` = `'shunit-hayam-budget.scenarios.v1'` כ-JSON של המערך (`persistScenarios`, 1920-1926), ונטענת באתחול דרך `loadPersistedScenarios` (1928-1935, 2374). בטעינה כל תרחיש עובר `sanitizeScenarios` (1938-1949): `id` חסר או כפול מוחלף בחדש, `name` חסר מקבל `` `תרחיש ${idx + 1}` ``, ו-`state` עובר `normalizeState`.
אחרי כל שינוי ברשימה נקרא `scenariosChanged()` (1955-1959): שמירה, עדכון `scenario-count`, ורינדור מחדש של הטבלה אם טאב ההשוואה מוצג.

### 9.2 פעולות

| פעולה | פונקציה | ממשק | שורות |
|---|---|---|---|
| שמירה | `saveScenario(name)` - מוסיף תרחיש מהמצב הנוכחי ומחזיר אותו | `btn-save-scenario` או Enter ב-`scenario-name`, דרך `saveScenarioFromUI()` (מנקה את השדה, toast `התרחיש "X" נשמר להשוואה`) | 1961-1974 |
| טעינה למחשבון | `loadScenario(id)` - `setState(sc.state)`. id לא מוכר: שגיאה `Unknown scenario: ...` | "טען למחשבון" בטבלה, ואז מעבר לטאב המחשבון ו-toast `התרחיש "X" נטען למחשבון` | 1976-1981, 2391-2394 |
| שינוי שם | `renameScenario(id, name)` - שם ריק לא משנה דבר | "שנה שם" בטבלה, דרך `window.prompt('שם חדש לתרחיש:', ...)` | 1990-1996, 2395-2397 |
| מחיקה | `deleteScenario(id)` - מחזיר `true` אם נמחק | "מחק" בטבלה, אחרי `window.confirm('למחוק את התרחיש "X"?')` | 1983-1988, 2398-2400 |

טעינת תרחיש מחליפה את מצב המחשבון ואינה משנה את התרחיש השמור. אין עדכון של תרחיש קיים מהמחשבון: שומרים תרחיש חדש ומוחקים את הישן. אין הגבלה על מספר התרחישים, ושמות כפולים מותרים.

### 9.3 טאב ההשוואה - `renderCompare()` (2003-2103)
- HTML: `tab-compare` (710-727), עם `compare-empty` (719), `compare-scroll-hint` (722), `compare-table-wrap` (723) ו-`compare-table` (724).
- בלי תרחישים מוצגת ההודעה ב-`compare-empty` והטבלה מוסתרת.
- הנתונים מ-`compareScenarios()` (1999-2001): לכל תרחיש `{ id, name, state, results }`, כאשר `results = computeBudget(sc.state)` מחושב מחדש בכל רינדור לפי הקבועים והתצורה הנוכחיים.
- עמודה לכל תרחיש, לפי סדר השמירה. כותרת העמודה: שם התרחיש ושלושת הכפתורים. עמודת התוויות דביקה (`sticky right-0`), ובמסך צר היא ברוחב קבוע של `7rem` והתוויות נשברות לשורות (2023). ערכים מספריים לא נשברים, וטקסט (שכונה, מסלול) נשבר (2044).
- **רמז גלילה** - `updateCompareScrollHint()` (2105-2110): הפסקה `compare-scroll-hint` ("יש עוד תרחישים - גללו את הטבלה הצידה.") מוצגת רק כשהטבלה רחבה מהמכל שלה (`scrollWidth > clientWidth + 1`). נמדד בסוף כל רינדור, שוב אחרי 300 מילישניות (2100-2102), ובכל `resize` של החלון (2403).
- **הפרש** (`diff`): מתחת לערך מוצג ההפרש מול התרחיש הראשון, "+" באדום לעלייה ו-"-" בירוק לירידה. הפרש 0 לא מוצג (2035-2040).
- **הנמוך ביותר** (`best`): התא עם הערך הנמוך מסומן בירוק, רק כשיש יותר מתרחיש אחד. בשוויון מסומנים כל התאים השווים (2032, 2041).

שורות הטבלה, לפי הסדר:

| חלק | שורות | עיצוב | שורות מקור |
|---|---|---|---|
| תוצאות | סה"כ עלות משוערת (`grandTotal`, diff + best), החזר חודשי לבנק (`combinedMonthly`, diff + best), אחוז מההכנסה נטו (`incomePct`), סך הריבית לבנק (`combinedInterest`, diff), השלמת ותק לקיבוץ, גמרים קומה א' (`upperFloorCost`), עלויות הכרחיות, שדרוגים וליווי, הצמדה למדד (`indexationCost`), רזרבת בלת"ם (`bufferCost`) | NIS, אחוז ב-Y + `%` | 2063-2073 |
| מימון | סל 1 (למשכנתא), סל 2 (מחוץ למשכנתא), הון עצמי מינימלי לסל 1 (25%), סכום המשכנתא, החזר משכנתא חודשי, הלוואה רגילה וקצרה (`gapLoanNeeded`), החזר הלוואה חודשי | NIS | 2075-2082 |
| הגדרות התרחיש | שכונה (`name`), מסלול בנייה (`label`), תרחיש בסיס (`PRESET_LABELS[preset]`, או `מותאם אישית (בסיס: ...)` כש-`preset` הוא `null`), ואז 8 הפרמטרים של `STATIC_PARAMS` לפי `label` | ₪: NIS. %: Y + `%`. שנים: Y | 2084-2091 |
| סעיפי עלות | 11 הסעיפים לפי `item.title`, מתוך `state.values` | NIS | 2093-2096 |

כפתור "הדפסה" (717) מדפיס את הטבלה (המחשבון מוסתר בזמן שהטאב מוצג).

---

## 10. קובץ הייצוא והטעינה

### 10.1 ייצוא - `exportToFile()` (2123-2135)
יוצר `Blob` מסוג `application/json` עם `JSON.stringify(data, null, 2)` ומוריד אותו בשם `` `${FILE_APP_ID}-${exportedAt.slice(0, 10)}.json` ``, למשל `shunit-hayam-budget-2026-12-20.json` (התאריך לפי UTC). toast: `הקובץ יוצא (N תרחישים + המצב הנוכחי)`.

מבנה הקובץ - `buildExportData()` (2112-2121):

```json
{
  "app": "shunit-hayam-budget",
  "appVersion": "2.0.1",
  "formatVersion": 1,
  "exportedAt": "2026-12-20T18:12:48.414Z",
  "current": {
    "neighborhood": "shunit",
    "mode": "full",
    "preset": "realistic",
    "basePreset": "realistic",
    "values": {
      "seniority": 12, "upperFloor": 335000, "indexation": 5, "buffer": 15,
      "equity": 350000, "years": 20, "rate": 5.3, "income": 22000,
      "kitchen": 70000, "ac": 55000, "yard": 35000, "pergola": 20000,
      "carpentry": 55000, "tiling_bath": 45000, "aluminum": 35000, "electric": 25000,
      "tenant_changes": 25000, "appliances_move": 25000, "pro_guidance": 25000
    },
    "edited": []
  },
  "scenarios": [
    { "id": "sc_...", "name": "...", "state": { "...": "אותו מבנה כמו current" } }
  ]
}
```

| שדה | מקור | שורה |
|---|---|---|
| `app` | `FILE_APP_ID` | 2114 |
| `appVersion` | `APP_VERSION` | 2115 |
| `formatVersion` | `FILE_FORMAT_VERSION` | 2116 |
| `exportedAt` | `new Date().toISOString()` | 2117 |
| `current` | `getState()` - מצב המחשבון ברגע הייצוא | 2118 |
| `scenarios` | כל התרחישים השמורים, `{ id, name, state }` | 2119 |

הקובץ מכיל קלט בלבד (מצבים). תוצאות החישוב אינן נשמרות ומחושבות מחדש אחרי טעינה.

### 10.2 טעינה - `handleImportFile(file)` (2153-2167) ו-`importData(data)` (2141-2151)
הקובץ נקרא ב-`FileReader.readAsText`, מפוענח ב-`JSON.parse` ונמסר ל-`importData`. כל הבדיקות נעשות לפני שמשהו משתנה, כך שקובץ לא תקין לא משנה דבר:
1. `data` אינו אובייקט: `הקובץ אינו בפורמט JSON תקין`.
2. `data.app !== FILE_APP_ID`: `הקובץ לא נוצר במחשבון הזה`.
3. `formatVersion` אינו מספר או גדול מ-`FILE_FORMAT_VERSION`: `גרסת הקובץ אינה נתמכת`.
4. `sanitizeScenarios(data.scenarios || [])` ו-`normalizeState(data.current)` (אם `current` קיים) - שגיאה בכל אחד מהם עוצרת את הטעינה.

אחרי הבדיקות: רשימת התרחישים **מוחלפת** (לא ממוזגת) ברשימה מהקובץ, המחשבון עובר ל-`current` אם קיים, ונקרא `scenariosChanged()`. מוחזר `{ scenarios: N, stateRestored: true | false }`.
toast בהצלחה: `הקובץ נטען: N תרחישים + המצב הנוכחי`. בכישלון: `הטעינה נכשלה: <הודעת השגיאה>` (וגם `console.error`). כשל קריאה: `הטעינה נכשלה: לא ניתן לקרוא את הקובץ`.
ערכים בקובץ שחורגים מהטווח מוגבלים אליו ומעוגלים ל-0.01, וערכים חסרים מושלמים לפי 3.5.

---

## 11. API

`window.BudgetAPI` (2173-2253) חושף שליטה בפרמטרים, במצב, בתרחישים ובייצוא / טעינה. התיעוד המלא נמצא ב-`docs/API.md`.
