# מחשבון תקציב שונית / הים - מסמך פרמטרים מלא

מקור: `index.html` (1,695 שורות, קובץ יחיד). כל מספרי השורות מתייחסים לקובץ הזה.
כל ערך כאן הועתק מהמקור. ערכים שחושבו (ולא כתובים במקור) מסומנים "מחושב".
הערה: בטקסטים במקור מופיע התו "–" (en dash, U+2013). במסמך הזה הוא הוחלף ב-"-" בציטוטים.

מבנה הקובץ: `<head>` ו-CSS בשורות 1-137, HTML בשורות 138-691, JavaScript בשורות 693-1693.

---

## 1. קבועים ואובייקטי תצורה

### 1.1 קבועים סקלריים

| שם | ערך | יחידה | משמעות | שורה |
|---|---|---|---|---|
| `MAX_SENIORITY_YEARS` | `20.16` | שנים | מספר שנות הוותק לזכאות מלאה | 698 |
| `POINT_VALUE_NIS` | `60000` | ₪ לשנת ותק | שווי שנת ותק אחת | 699 |
| `BASE_HOUSE_VALUE` | `Math.round(MAX_SENIORITY_YEARS * POINT_VALUE_NIS)` = 1,209,600 (מחושב, תואם להערה בשורה 696) | ₪ | "בסיס בית (מעטפת)", זהה בשתי השכונות | 700 |
| `SHORT_LOAN_YEARS` | `7` | שנים | תקופת ההלוואה הרגילה והקצרה (פער) | 703 |
| `SHORT_LOAN_RATE` | `7.0` | % שנתי | ריבית ההלוואה הקצרה | 704 |
| `B1_MIN_EQUITY_PCT` | `25` | % | הון עצמי מינימלי במזומן מתוך סל 1 (קבוע, אין לו פקד) | 706 |

### 1.2 ערכים קבועים שכתובים בתוך פונקציות (לא כקבוע בעל שם)

| ערך | משמעות | שורה |
|---|---|---|
| `indexPresets = { minimal: 3, realistic: 5, upgraded: 6.5 }` | אחוז הצמדה לפי תרחיש | 1291 |
| `bufferPresets = { minimal: 10, realistic: 15, upgraded: 15 }` | אחוז בלת"מ לפי תרחיש | 1292 |
| `20` | ברירת מחדל לתקופת משכנתא אם הערך לא נקרא (`\|\| 20`) | 1416 |
| `5.3` | ברירת מחדל לריבית אם הערך לא נקרא (`\|\| 5.3`) | 1417 |
| `22000` | ברירת מחדל להכנסה אם הערך לא נקרא (`\|\| 22000`) | 1510 |
| `30`, `38` | ספי עומס החזר מההכנסה (%) | 1530, 1536 |
| `100000` | סף "כסף פנוי נמוך" לאזהרה (₪) | 1553 |
| `3000` | משך הצגת ה-toast (מילישניות) | 1570 |

### 1.3 `NEIGHBORHOOD_CONFIG` (שורות 711-791)

מבנה: `{ [neighborhoodId]: { id, name, defaultMode, modes: { [modeId]: {...} } } }`.
שדות מסלול: `id`, `label`, `shortLabel`, `badge`, `hasUpperFinish`, `tooltipTitle`, `tooltipText`, ואחד מהשניים: `upperFloor { min, max, presets { minimal, realistic, upgraded }, note }` (כש-`hasUpperFinish: true`) או `shellNotice` (כש-`false`).

#### `shunit` (שורות 712-743)
- `id: 'shunit'`, `name: 'שכונת השונית'`, `defaultMode: 'full'` (713-715)

| מסלול | `label` | `shortLabel` | `badge` | `hasUpperFinish` | `upperFloor.min` | `upperFloor.max` | presets minimal / realistic / upgraded | שורות |
|---|---|---|---|---|---|---|---|---|
| `full` | גמר פנים מלא (מוגדל) | גמר פנים מלא | הנפוץ למשפחות | `true` | 280000 | 430000 | 285000 / 335000 / 390000 | 717-731 |
| `shell` | מעטפת בלבד (ללא גמר) | מעטפת בלבד | דחיית עלות | `false` | - | - | - | 732-741 |

- `full.tooltipTitle`: 'מה זה "גמר פנים מלא" בשונית?' (723). `tooltipText` בשורה 724.
- `full.upperFloor.note` (729): מזכיר 255 אש"ח במכרז קודם, אומדן ריאלי 320-360 אש"ח, אזכור 2 חדרי רחצה.
- `shell.tooltipTitle`: 'מה זה "מעטפת בלבד" בשונית?' (738). `tooltipText` (739) מזכיר קומת קרקע ~120 מ"ר.
- `shell.shellNotice` (740): עלות גמר 0 ₪, ~120 מ"ר, השלמה עתידית יקרה ב-25%-35%.

#### `hayam` (שורות 744-790)
- `id: 'hayam'`, `name: 'שכונת הים'`, `defaultMode: 'full'` (745-747)

| מסלול | `label` | `shortLabel` | `badge` | `hasUpperFinish` | `upperFloor.min` | `upperFloor.max` | presets minimal / realistic / upgraded | שורות |
|---|---|---|---|---|---|---|---|---|
| `full` | עם קומה א' מלאה (65.6 מ"ר) | קומה א' מלאה (65.6 מ"ר) | מקסימום חדרים | `true` | 255000 | 390000 | 255000 / 300000 / 350000 | 749-763 |
| `reduced` | עם קומה א' מצומצמת (45.4 מ"ר) | קומה א' מצומצמת (45.4 מ"ר) | חיסכון ~100 אש"ח | `true` | 195000 | 310000 | 200000 / 235000 / 280000 | 764-778 |
| `none` | בלי קומה א' (קומת קרקע בלבד) | בלי קומה א' | תקציב מינימלי | `false` | - | - | - | 779-788 |

- `full.tooltipText` (756): 65.6 מ"ר, 3 חדרים/יחידת הורים, קומת קרקע 97 מ"ר. `note` (761): 255 אש"ח, קרוב ל-300 אש"ח, אומדן 290-330 אש"ח.
- `reduced.tooltipText` (771): קטנה בכ-20 מ"ר, 45.4 במקום 65.6 מ"ר, 2 חדרים וחדר רחצה. `note` בשורה 776.
- `none.tooltipText` (786): קומת קרקע 97 מ"ר. `shellNotice` (787): 97 מ"ר, 2 חדרים כולל ממ"ד.

המחרוזות `note` ו-`shellNotice` מכילות HTML (`<strong>`) ומוזרקות דרך `innerHTML` (1219, 1223).

### 1.4 `mandatoryItems` - סעיפי חובה, כולם בסל 2 (שורות 801-886)

שדות לכל פריט: `id`, `title`, `desc`, `sizeSensitive`, `sizeNote { shunit, hayam }`, `min`, `max`, `step`, `value`, `presetsByContext`.
`value` במערך = ערך התחלתי, נדרס מיד ב-`applyPreset` בזמן `initApp`.
מפתחות `presetsByContext`: `shunit_full`, `shunit_shell`, `hayam_full`, `hayam_reduced`, `hayam_none`. כל תא: minimal / realistic / upgraded (₪).

| `id` | `title` | min | max | step | value | shunit_full | shunit_shell | hayam_full | hayam_reduced | hayam_none | שורות |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `kitchen` | מטבח (לאחר זיכוי קיבוץ) | 35000 | 150000 | 5000 | 70000 | 50000 / 70000 / 115000 | 50000 / 70000 / 115000 | 45000 / 65000 / 105000 | 45000 / 65000 / 105000 | 45000 / 65000 / 105000 | 802-822 |
| `ac` | מיזוג אוויר (צנרת, יחידות והתקנה) | 20000 | 90000 | 5000 | 55000 | 40000 / 55000 / 75000 | 25000 / 35000 / 50000 | 35000 / 45000 / 65000 | 30000 / 40000 / 60000 | 20000 / 30000 / 45000 | 823-843 |
| `yard` | ריצוף מרפסות, פיתוח חצר ומחסן | 15000 | 75000 | 5000 | 35000 | 20000 / 35000 / 55000 | 20000 / 35000 / 55000 | 15000 / 25000 / 45000 | 15000 / 25000 / 45000 | 15000 / 25000 / 45000 | 844-864 |
| `pergola` | קירוי והצללת פרגולות | 10000 | 45000 | 2500 | 20000 | 12500 / 20000 / 35000 | 12500 / 20000 / 35000 | 10000 / 15000 / 27500 | 10000 / 15000 / 27500 | 10000 / 15000 / 27500 | 865-885 |

כל ארבעת הפריטים: `sizeSensitive: true`, עם `sizeNote` נפרד ל-`shunit` ול-`hayam` (807-810, 828-831, 849-852, 870-873).

### 1.5 `upgradeItems` - שדרוגים, שינויי דיירים וליווי (שורות 892-1028)

| `id` | `title` | סל | sizeSensitive | min | max | step | value | shunit_full | shunit_shell | hayam_full | hayam_reduced | hayam_none | שורות |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `carpentry` | נגרות, ארונות קיר וחדרי רחצה | 2 | true | 15000 | 115000 | 5000 | 55000 | 30000 / 55000 / 90000 | 20000 / 35000 / 60000 | 25000 / 50000 / 85000 | 20000 / 40000 / 70000 | 15000 / 30000 / 50000 | 893-913 |
| `tiling_bath` | שדרוג ריצוף, חיפויים וכלים סניטריים | 1 | true | 10000 | 85000 | 5000 | 45000 | 20000 / 45000 / 70000 | 15000 / 30000 / 50000 | 15000 / 35000 / 60000 | 15000 / 30000 / 50000 | 10000 / 25000 / 40000 | 914-934 |
| `aluminum` | שדרוגי אלומיניום ופתחים | 1 | true | 0 | 65000 | 5000 | 35000 | 20000 / 35000 / 55000 | 15000 / 30000 / 45000 | 15000 / 25000 / 45000 | 15000 / 25000 / 40000 | 10000 / 20000 / 35000 | 935-955 |
| `electric` | חשמל, תקשורת ותאורה | 2 | true | 7500 | 50000 | 2500 | 25000 | 15000 / 25000 / 40000 | 10000 / 17500 / 27500 | 12500 / 20000 / 35000 | 10000 / 17500 / 30000 | 7500 / 15000 / 25000 | 956-976 |
| `tenant_changes` | שינויי דיירים (חלוקה פנימית / רחצה) | 1 | false | 0 | 80000 | 5000 | 25000 | 0 / 25000 / 55000 | 0 / 10000 / 25000 | 0 / 20000 / 50000 | 0 / 15000 / 40000 | 0 / 10000 / 25000 | 977-993 |
| `appliances_move` | מוצרי חשמל, מקלחונים, וילונות ומעבר | 2 | false | 10000 | 60000 | 5000 | 25000 | 15000 / 25000 / 45000 | 15000 / 25000 / 40000 | 15000 / 25000 / 45000 | 15000 / 25000 / 40000 | 15000 / 25000 / 40000 | 994-1010 |
| `pro_guidance` | ליווי מקצועי (מעצבת / ייעוץ משכנתא / בדק בית) | 2 | false | 0 | 65000 | 5000 | 25000 | 5000 / 25000 / 50000 | 5000 / 15000 / 35000 | 5000 / 25000 / 50000 | 5000 / 20000 / 45000 | 5000 / 15000 / 35000 | 1011-1027 |

שיוך הסלים לא שמור על הפריט עצמו. הוא מקודד לפי `id` בתוך `recalculateAll` (1402, 1406) ומתועד בהערה בשורה 890.

---

## 2. פקדי קלט

### 2.1 פקדים סטטיים ב-HTML

| id | תווית | סוג | min | max | step | ברירת מחדל | כותב ל- | שורות |
|---|---|---|---|---|---|---|---|---|
| `num-seniority` | שנות הוותק המצרפי של התא המשפחתי: | number | 0 | 20.16 | 0.1 | 12 | מעתיק ל-`slider-seniority.value` (אחרי הגבלה ל-0..20.16), ואז `recalculateAll` | 262, 1661-1668 |
| `slider-seniority` | (אותה תווית, ללא `for` משלו) | range | 0 | 20.16 | 0.16 | 12 | מקור האמת לוותק. מעדכן את `num-seniority` ואז `recalculateAll` | 268, 1656-1659 |
| `slider-upper-floor` | גמרים לקומה א' | range | 280000 | 430000 | 5000 | 335000 | נקרא ישירות ב-`recalculateAll`. min/max/value נדרסים לפי מסלול ב-`syncUpperFloorSection`. מבטל תרחיש פעיל | 319, 1213-1215, 1670-1675 |
| `slider-indexation` | הצמדה צפויה למדד עד מועדי התשלום בפועל | range | 0 | 10 | 0.5 | 5 | נקרא ישירות. נדרס ב-`applyPreset`. מבטל תרחיש פעיל | 387, 1293 |
| `slider-buffer` | רזרבת בלת"מים (Buffer) - המלצה מקצועית: 10%-15% | range | 5 | 20 | 1 | 15 | נקרא ישירות. נדרס ב-`applyPreset`. מבטל תרחיש פעיל | 407, 1294 |
| `slider-equity` | כסף פנוי שיש לכם בצד: | range | 0 | 1500000 | 25000 | 350000 | נקרא ישירות (`equity`) | 563, 1415 |
| `slider-years` | תקופת המשכנתא | range | 10 | 25 | 1 | 20 | נקרא ישירות (`loanYears`) | 592, 1416 |
| `slider-rate` | ריבית משכנתא | range | 4.0 | 7.5 | 0.1 | 5.3 | נקרא ישירות (`annualRate`) | 599, 1417 |
| `slider-income` | הכנסה חודשית נטו של הבית: | range | 10000 | 45000 | 1000 | 22000 | נקרא ישירות (`netIncome`) | 658, 1510 |

`step` של `slider-upper-floor` לא משתנה לפי מסלול (נשאר 5000).

תוויות קצה סטטיות מתחת לסליידרים:
- הצמדה (389-391): "0% (תשלום מיידי)", "5% (כ-2.5% לשנה)", "10% (עיכוב / אינפלציה)".
- בלת"מ (409-411): "5% (סיכון גבוה)", "15% (סטנדרט מקצועי)", "20% (שמרני)".
- כסף פנוי (565-567): "0 ₪", "750 אש"ח", "1.5 מיליון ₪".
- הכנסה (660-662): "10,000 ₪", "27,000 ₪", "45,000 ₪".
- קומה א' (316-317): `upper-floor-min-label`, `upper-floor-max-label` - מתעדכנות ב-JS (1217-1218).

### 2.2 סליידרים דינמיים (נוצרים ב-`renderSliderGroup`, שורות 1160-1200)

11 סליידרים: `slider-{id}` לכל פריט ב-`mandatoryItems` (מכל `mandatory-items-container`, שורה 339) וב-`upgradeItems` (מכל `upgrade-items-container`, שורה 357).
ids: `slider-kitchen`, `slider-ac`, `slider-yard`, `slider-pergola`, `slider-carpentry`, `slider-tiling_bath`, `slider-aluminum`, `slider-electric`, `slider-tenant_changes`, `slider-appliances_move`, `slider-pro_guidance`.
- סוג range. `min`/`max`/`step`/`value` מהפריט (1184). טווחים בטבלאות 1.4 ו-1.5.
- תווית: `item.title`, מתחתיה `item.desc`, ואם `sizeSensitive` וקיים `sizeNote` לשכונה - תג עם "📐" (1165-1169).
- תוויות קצה: `formatNIS(item.min)` ו-`formatNIS(item.max)` (1186-1187).
- אירוע `input` (1193-1198): `item.value = parseFloat(value)`, עדכון `val-{id}`, `clearActivePresets()`, `recalculateAll()`.
- צבע הערך: `text-indigo-900` לחובה, `text-violet-900` לשדרוגים (1287-1288).

### 2.3 כפתורים

| id / מיקום | טקסט | פעולה | שורות |
|---|---|---|---|
| `btn-shunit` | שכונת השונית | `setNeighborhood('shunit')` | 167 |
| `btn-hayam` | שכונת הים | `setNeighborhood('hayam')` | 170 |
| `preset-minimal` | מינימום הכרחי | `applyPreset('minimal')` | 222 |
| `preset-realistic` | ריאלי מומלץ (מסומן כברירת מחדל) | `applyPreset('realistic')` | 225 |
| `preset-upgraded` | משודרג | `applyPreset('upgraded')` | 228 |
| כרטיסי מסלול בתוך `mode-buttons-container` (ללא id, `div role="button" tabindex="0"`) | `mode.label` + `mode.badge` | `setBuildMode(mode.id)` בלחיצה, Enter או רווח | 1050-1085 |
| כפתור "?" בכל כרטיס מסלול | ? | לחיצה: `toggleModeTooltip` (עם `stopPropagation`). ריחוף: `previewModeTooltip` / `resetTooltipPreview` | 1074-1082 |
| כפתורי מעבר מהיר בתוך `section2-quick-switch` (ללא id) | `mode.shortLabel` | `setBuildMode(mode.id)` | 1089-1101 |
| "✕" בתוך תיבת ההסבר (רק כשההסבר נעוץ) | ✕ | `closeModeTooltip()` | 1133 |
| ללא id | העתק לווטסאפ | `copySummary()` | 500 |
| ללא id | הדפסה / PDF | `window.print()` | 506 |

מספר כרטיסי המסלול: 2 בשונית (`full`, `shell`), 3 בים (`full`, `reduced`, `none`).

---

## 3. מצב היישום (state)

אין אובייקט state מרכזי. המצב מפוזר בין משתנים גלובליים, מערכי הפריטים וערכי ה-DOM. אין שמירה (אין `localStorage`, אין פרמטרים ב-URL) - רענון מאפס הכול.

### 3.1 משתנים גלובליים (שורות 793-796)

| משתנה | ברירת מחדל | ערכים אפשריים | מי משנה |
|---|---|---|---|
| `selectedNeighborhoodId` | `'shunit'` | `'shunit'`, `'hayam'` | `setNeighborhood` (1228) |
| `selectedModeId` | `'full'` | שונית: `full`, `shell`. ים: `full`, `reduced`, `none` | `setNeighborhood` (1229), `setBuildMode` (1251) |
| `currentPreset` | `'realistic'` | `'minimal'`, `'realistic'`, `'upgraded'`, `null` (אחרי כיוון ידני) | `applyPreset` (1266), `clearActivePresets` (1258) |
| `activeTooltipModeId` | `null` | id של מסלול או `null` | `toggleModeTooltip`, `closeModeTooltip`, `setNeighborhood`, `setBuildMode` |

### 3.2 מצב בתוך מערכי הפריטים
`item.value` לכל אחד מ-11 הפריטים (4 ב-`mandatoryItems`, 7 ב-`upgradeItems`). אחרי `initApp` הערכים הם תרחיש `realistic` של `shunit_full`:
kitchen 70000, ac 55000, yard 35000, pergola 20000, carpentry 55000, tiling_bath 45000, aluminum 35000, electric 25000, tenant_changes 25000, appliances_move 25000, pro_guidance 25000.

### 3.3 מצב שנשמר רק ב-DOM (נקרא בכל `recalculateAll`)

| מקור | ברירת מחדל | משתנה מקומי |
|---|---|---|
| `slider-seniority.value` | 12 | `seniorityYears` |
| `slider-upper-floor.value` | 335000 | `upperFloorCost` |
| `slider-indexation.value` | 5 | `indexPct` |
| `slider-buffer.value` | 15 | `bufferPct` |
| `slider-equity.value` | 350000 | `equity` |
| `slider-years.value` | 20 | `loanYears` |
| `slider-rate.value` | 5.3 | `annualRate` |
| `slider-income.value` | 22000 | `netIncome` |

---

## 4. נוסחאות חישוב

כל החישוב ב-`recalculateAll()` (1322-1560), עטוף ב-`try/catch` שכותב `console.error` (1557-1559). חישוב ההלוואה ב-`calculateMonthlyMortgage()` (1302-1316).

### 4.1 ותק (1328-1334)
```
seniorityYears = parseFloat(slider-seniority.value)   // NaN -> 0
seniorityYears = min(MAX_SENIORITY_YEARS, max(0, seniorityYears))
missingYears   = max(0, MAX_SENIORITY_YEARS - seniorityYears)
entitlement    = round(seniorityYears * POINT_VALUE_NIS)
seniorityCost  = round(missingYears * POINT_VALUE_NIS)
```
`BASE_HOUSE_VALUE = round(20.16 * 60000)` (700) מוצג כמו שהוא ואינו נכנס לשום סכום.

### 4.2 גמרים קומה א' (1342-1344)
```
upperFloorCost = mode.hasUpperFinish ? round(parseFloat(slider-upper-floor.value) || 0) : 0
```

### 4.3 סכומי קבוצות (1348, 1352)
```
mandatoryTotal = round(Σ mandatoryItems[i].value)
upgradesTotal  = round(Σ upgradeItems[i].value)
```

### 4.4 הצמדה ובלת"מ (1356-1362)
```
indexPct  = parseFloat(slider-indexation.value) || 0
bufferPct = parseFloat(slider-buffer.value) || 0
indexationCost       = round((seniorityCost + upperFloorCost) * indexPct / 100)
subtotalBeforeBuffer = seniorityCost + upperFloorCost + mandatoryTotal + upgradesTotal + indexationCost
bufferCost           = round(subtotalBeforeBuffer * bufferPct / 100)
riskTotal            = indexationCost + bufferCost
```
ההצמדה מחושבת רק על ותק + קומה א'. הבלת"מ מחושב על הכול כולל ההצמדה.

### 4.5 סה"כ (1371)
```
grandTotal = seniorityCost + upperFloorCost + mandatoryTotal + upgradesTotal + riskTotal
```

### 4.6 גרף התפלגות (1386-1396)
רוחב כל מקטע = `(רכיב / grandTotal) * 100` באחוזים, ללא עיגול. אם `grandTotal <= 0` כל המקטעים `0%`.

### 4.7 פיצול לסלים (1399-1407)
```
getUpgradeVal(id)       = round(upgradeItems.find(id).value || 0)
housingEligibleUpgrades = tiling_bath + aluminum + tenant_changes
basket1Total            = seniorityCost + upperFloorCost + housingEligibleUpgrades
outsideUpgrades         = carpentry + electric + appliances_move + pro_guidance
basket2Total            = mandatoryTotal + outsideUpgrades + riskTotal
```
`basket1Total + basket2Total = grandTotal` כל עוד כל 7 ה-ids של השדרוגים משויכים לאחד הסלים. כל ה-`riskTotal` (כולל ההצמדה על רכיבי סל 1) נמצא בסל 2.

### 4.8 הון עצמי ומימון (1415-1443)
```
equity     = round(parseFloat(slider-equity.value) || 0)
loanYears  = parseInt(slider-years.value, 10) || 20
annualRate = parseFloat(slider-rate.value) || 5.3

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

### 4.9 שפיצר - `calculateMonthlyMortgage(principal, annualRatePercent, years)` (1302-1316)
```
אם principal <= 0: { monthly: 0, totalInterest: 0 }
monthlyRate = (annualRatePercent / 100) / 12
totalMonths = years * 12
אם monthlyRate === 0: { monthly: principal / totalMonths, totalInterest: 0 }
factor        = (1 + monthlyRate) ^ totalMonths
monthly       = principal * (monthlyRate * factor) / (factor - 1)
totalInterest = max(0, monthly * totalMonths - principal)
```
הפונקציה מחזירה ערכים לא מעוגלים. שימושים (1467-1471):
```
housingCalc      = calculateMonthlyMortgage(housingLoanNeeded, annualRate, loanYears)
gapCalc          = calculateMonthlyMortgage(gapLoanNeeded, SHORT_LOAN_RATE, SHORT_LOAN_YEARS)
combinedMonthly  = housingCalc.monthly + gapCalc.monthly
combinedInterest = housingCalc.totalInterest + gapCalc.totalInterest
```

### 4.10 עומס מול הכנסה (1510-1514)
```
netIncome     = parseFloat(slider-income.value) || 22000
incomePct     = netIncome > 0 ? (combinedMonthly / netIncome) * 100 : 0
clampedBarPct = min(100, max(0, incomePct))
```

### 4.11 כללי עיגול
- `Math.round` לשקל שלם על: `entitlement`, `seniorityCost`, `upperFloorCost`, `mandatoryTotal`, `upgradesTotal`, `indexationCost`, `bufferCost`, `equity`, `b1RequiredEquity`, וכל ערך מ-`getUpgradeVal`.
- החזרים חודשיים וריבית כוללת לא מעוגלים בחישוב. העיגול נעשה רק בהצגה דרך `formatNIS`.
- `formatNIS(num)` (1030-1032): `Math.round(num).toLocaleString('he-IL') + ' ₪'`.

### 4.12 הבדלים בין שכונות ומסלולים
- זכאות הוותק, `POINT_VALUE_NIS` ו-`BASE_HOUSE_VALUE` זהים בשתי השכונות.
- ההבדלים היחידים בחישוב: טווח וברירות המחדל של `slider-upper-floor` (1.3), האם `upperFloorCost` מאופס (`hasUpperFinish`), וערכי התרחיש של 11 הפריטים לפי `getContextKey()` = `` `${selectedNeighborhoodId}_${selectedModeId}` `` (1034-1036).
- טווחי min/max/step של 11 הפריטים אינם משתנים לפי שכונה או מסלול.

### 4.13 דוגמת ברירת מחדל (מחושב, תואם לערכים הסטטיים ב-HTML)
שונית, `full`, `realistic`, ותק 12, כסף פנוי 350,000, 20 שנה, 5.3%, הכנסה 22,000:
seniorityCost 489,600. upperFloorCost 335,000. mandatoryTotal 180,000. upgradesTotal 235,000. indexationCost 41,230. bufferCost 192,125. riskTotal 233,355. grandTotal 1,472,955. basket1 929,600. basket2 543,355. b1RequiredEquity 232,400. housingLoanNeeded 697,200. gapLoanNeeded 425,755.
החזרים (מחושב בהרצת הנוסחה של 4.9 ב-Node): משכנתא 4,717.54, הלוואה 6,425.78, סה"כ 11,143.32, ריבית כוללת 549,019.82, 50.65% מההכנסה.
הערכים הסטטיים ב-HTML: משכנתא 4,718, הלוואה 6,426, סה"כ 11,144, ריבית 549,095, 51% (619, 629, 642, 647, 668). שני ערכים סטטיים אינם תואמים לחישוב: הסה"כ החודשי (11,144 מול 11,143 שיוצג בפועל) והריבית (549,095 מול 549,020). ראו סעיף 8, פריטים 4 ו-8.

---

## 5. רכיבי פלט

עיצוב: "NIS" = `formatNIS` (שקל שלם, מפריד אלפים של `he-IL`, סיומת " ₪").
לכל רכיב יש טקסט סטטי התחלתי ב-HTML שנדרס בריצה הראשונה של `recalculateAll`.

### 5.1 סעיפי העלות (עמודה ימנית)

| id | מציג | מקור | עיצוב | שורת HTML | שורת JS |
|---|---|---|---|---|---|
| `out-seniority-cost` | עלות השלמת ותק | `seniorityCost` | NIS | 252 | 1336 |
| `out-entitlement` | שווי זכאות שנצברה | `entitlement` | NIS | 273 | 1337 |
| `out-missing-years` | שנות ותק חסרות | `missingYears` | `toFixed(2)` והסרת `.00` בלבד | 277 | 1338 |
| `out-base-house` | בסיס בית (מעטפת) | `BASE_HOUSE_VALUE` | NIS | 281 | 1339 |
| `out-upper-floor` | עלות גמרים קומה א' | `upperFloorCost` | NIS | 301 | 1345 |
| `section2-active-mode-label` | שם המסלול הפעיל | `mode.label` | טקסט | 307 | 1103 |
| `upper-floor-min-label` | תווית מינימום | `` `בסיסי מאוד (${round(min/1000)} אש"ח)` `` | טקסט | 316 | 1217 |
| `upper-floor-max-label` | תווית מקסימום | `` `תלוי מכרז ושינויים (עד ${round(max/1000)} אש"ח)` `` | טקסט | 317 | 1218 |
| `upper-floor-note` | הערת שטח למסלול | `mode.upperFloor.note` | HTML | 320 | 1219 |
| `upper-floor-shell-notice` | הודעה במסלול ללא גמר | `mode.shellNotice` | HTML | 312 | 1223 |
| `out-mandatory-total` | סה"כ עלויות הכרחיות | `mandatoryTotal` | NIS | 335 | 1349 |
| `val-{id}` (11 רכיבים) | ערך הסליידר של הפריט | `item.value` | NIS | - | 1180, 1195, 1282 |
| `out-upgrades-total` | סה"כ שדרוגים | `upgradesTotal` | NIS | 353 | 1353 |
| `out-risk-total` | הצמדה + בלת"מ | `riskTotal` | NIS | 371 | 1368 |
| `val-indexation-pct` | אחוז הצמדה | `indexPct` | `toFixed(1)`, הסרת `.0`, סיומת `%` | 383 | 1364 |
| `out-indexation-cost` | עלות הצמדה | `indexationCost` | NIS | 384 | 1365 |
| `val-buffer-pct` | אחוז בלת"מ | `bufferPct` | `Math.round` + `%` | 403 | 1366 |
| `out-buffer-cost` | עלות בלת"מ | `bufferCost` | NIS | 404 | 1367 |

### 5.2 כותרות, סרגל נייד וכרטיס הסיכום

| id | מציג | מקור | עיצוב | שורת HTML | שורת JS |
|---|---|---|---|---|---|
| `mode-selector-title` | כותרת בורר המסלול | `` `בחירת מסלול בנייה - ${cfg.name}:` `` | טקסט | 199 | 1042 |
| `mode-tooltip-box` | הסבר על מסלול | `tooltipTitle`, `tooltipText` | HTML | 209 | 1107-1136 |
| `mobile-grand-total` | סה"כ (סרגל דביק, מוסתר מ-`lg` ומעלה) | `grandTotal` | NIS | 183 | 1377 |
| `mobile-monthly` | החזר חודשי (סרגל דביק) | `combinedMonthly` | NIS + " / חודש" | 187 | 1506 |
| `summary-neighborhood-label` | כותרת הסיכום | `` `אומדן כולל - ${cfg.name} (${shortLabel})` `` | טקסט | 440 | 1104 |
| `summary-seniority-badge` | תג ותק | `seniorityYears` | `toFixed(2)`, הסרת `.00`, והסרת אפס אחרון. תבנית: `ותק: X שנים` | 441 | 1374-1375 |
| `out-grand-total` | סה"כ עלות משוערת למשפחה | `grandTotal` | NIS | 446 | 1376 |
| `bar-seniority`, `bar-upper`, `bar-mandatory`, `bar-upgrades`, `bar-risk` | מקטעי גרף ההתפלגות | 4.6 | `style.width` באחוזים | 452-456 | 1387-1395 |
| `sum-seniority` | השלמת ותק לקיבוץ | `seniorityCost` | NIS | 466 | 1379 |
| `sum-upper` | גמרים קומה א' | `upperFloorCost` | NIS | 473 | 1380 |
| `sum-mandatory` | עלויות הכרחיות (חובה) | `mandatoryTotal` | NIS | 480 | 1381 |
| `sum-upgrades` | שדרוגים, נגרות וליווי | `upgradesTotal` | NIS | 487 | 1382 |
| `sum-risk` | הצמדה למדד + רזרבת בלת"ם | `riskTotal` | NIS | 494 | 1383 |

### 5.3 מימון

| id | מציג | מקור | עיצוב | שורת HTML | שורת JS |
|---|---|---|---|---|---|
| `out-basket1` | סל 1: למשכנתא | `basket1Total` | NIS | 536 | 1409 |
| `out-basket2` | סל 2: מחוץ למשכנתא | `basket2Total` | NIS | 546 | 1410 |
| `out-baskets-check` | שורת בדיקה | `basket1Total + basket2Total` | `סל 1 + סל 2 = NIS (זהה לסה"כ העלות המשוערת)` | 552 | 1411-1412 |
| `val-equity` | כסף פנוי | `equity` | NIS | 560 | 1423 |
| `val-b1-equity-pct` | אחוז הון עצמי מינימלי | `B1_MIN_EQUITY_PCT` | `25%` | 576 | 1424 |
| `out-b1-required-equity` | הון עצמי מינימלי לסל 1 | `b1RequiredEquity` | NIS | 577 | 1425 |
| `val-years` | תקופת המשכנתא | `loanYears` | `N שנה` | 590 | 1426 |
| `val-rate` | ריבית משכנתא | `annualRate` | `toFixed(1)` + `%` | 597 | 1427 |
| `out-equity-allocation` | חלוקת הכסף הפנוי | `equity`, `equityToB1Min`, `equityToB2`, `extraAppliedToB1`, `b1EquityShortfall` | HTML, 3 נוסחים (סעיף 6.4) | 605 | 1446-1456 |
| `b1-shortfall-row` + `out-b1-shortfall` | התראת חוסר למינימום סל 1 | `b1EquityShortfall` | NIS, השורה מוסתרת כשאין חוסר | 609-612 | 1459-1465 |
| `out-housing-loan` | סכום המשכנתא | `housingLoanNeeded` | NIS | 617 | 1473 |
| `out-housing-monthly` | החזר חודשי משכנתא | `housingCalc.monthly` | NIS + " / חודש" | 619 | 1474 |
| `gap-loan-row` | שורת ההלוואה הקצרה | מוצגת כש-`gapLoanNeeded > 0` | - | 622 | 1476-1480 |
| `gap-loan-title` | כותרת ההלוואה | 2 נוסחים (6.4) | טקסט | 624 | 1485, 1488 |
| `gap-loan-desc` + `out-gap-loan` | סכום ההלוואה | `gapLoanNeeded` (ופירוק לסל 1 / סל 2 כשיש חוסר) | HTML. `out-gap-loan` נוצר מחדש בכל פעם דרך `innerHTML` | 625-627 | 1486, 1489 |
| `out-gap-monthly` | החזר חודשי הלוואה | `gapCalc.monthly` | NIS + " / חודש" | 629 | 1491 |
| `gap-covered-row` + `out-equity-leftover` | הודעת "מכוסה" | מוצגת כש-`gapLoanNeeded === 0`, 3 נוסחים (6.4) | טקסט | 632-635 | 1493-1502 |
| `out-monthly-payment` | החזר חודשי לבנק (משכנתא+הלוואה) | `combinedMonthly` | NIS | 642 | 1505 |
| `out-total-interest` | סך הריבית לבנק | `combinedInterest` | NIS | 647 | 1507 |
| `val-income` | הכנסה חודשית נטו | `netIncome` | NIS | 655 | 1511 |
| `out-income-pct` | אחוז מההכנסה | `incomePct` | `Math.round` + `%` (לא מוגבל ל-100) | 668 | 1521 |
| `out-income-bar` | פס עומס | `clampedBarPct` | `style.width`, מוגבל 0-100 | 671 | 1522 |
| `out-income-status` + `income-status-box` | טקסט וצבע מצב | ספים 30 / 38 (6.3) | טקסט + מחלקות צבע | 665, 673 | 1524-1548 |
| `financing-warning-note` | הערה ואזהרות מימון | 6.5 | HTML | 679 | 1550-1556 |
| `toast` + `toast-msg` | הודעת העתקה | `showToast(message)` | טקסט, 3 שניות | 141-146 | 1562-1571 |

### 5.4 טקסט ההעתקה לווטסאפ - `copySummary()` (1588-1647)
נבנה מקריאת הטקסטים שכבר מוצגים ב-DOM (לא מחישוב מחדש): `sum-*`, `out-grand-total`, `out-basket1`, `out-basket2`, `out-b1-required-equity`, `out-housing-loan`, `out-monthly-payment`, `out-income-pct`, ובתנאי גם `out-b1-shortfall` ו-`out-gap-loan`. הוותק, אחוז ההצמדה ואחוז הבלת"מ נקראים ישירות מהסליידרים.
התבנית בשורות 1616-1629. הכותרת משתמשת ב-`mode.label` (לא `shortLabel`).
העתקה: `navigator.clipboard.writeText` בהקשר מאובטח (1632-1633), אחרת `fallbackCopyText` עם `document.execCommand('copy')` (1573-1586).
הודעות toast: "סיכום התקציב הועתק! ניתן להדביק בווטסאפ", "לא ניתן להעתיק אוטומטית בדפדפן זה", "אירעה שגיאה בהעתקה".

---

## 6. התנהגות מותנית ומצבים

### 6.1 החלפת שכונה - `setNeighborhood(id)` (1227-1245)
1. `selectedModeId` חוזר ל-`defaultMode` של השכונה (`'full'` בשתיהן).
2. `activeTooltipModeId = null`.
3. מחלקות הכפתורים `btn-shunit` / `btn-hayam` מתחלפות.
4. `renderNeighborhoodAndModes()`.
5. `applyPreset(currentPreset || 'realistic', true)` - דורס את כל 11 הפריטים, את קומה א', את ההצמדה ואת הבלת"מ.

### 6.2 החלפת מסלול - `setBuildMode(modeId)` (1247-1255)
בודק שהמסלול קיים בשכונה (אחרת יוצא), מאפס הסבר נעוץ, מרנדר מחדש וקורא ל-`applyPreset(currentPreset || 'realistic', true)`.

`syncUpperFloorSection(presetLevel)` (1202-1225):
- `hasUpperFinish: true` - `upper-floor-controls` מוצג, `upper-floor-shell-notice` מוסתר, min/max/value של הסליידר מתעדכנים, תוויות והערה מתעדכנות.
- `hasUpperFinish: false` (`shunit.shell`, `hayam.none`) - הפקדים מוסתרים, מוצגת `shellNotice`, ו-`upperFloorCost = 0`.

`renderNeighborhoodAndModes()` (1038-1105): רשת כרטיסי המסלול היא `sm:grid-cols-3` כשיש בדיוק 3 מסלולים, אחרת `sm:grid-cols-2` (1045-1047).

### 6.3 תרחישים - `applyPreset(level, reRenderItems = false)` (1264-1297)
- מסמן את כפתור התרחיש, קורא ל-`syncUpperFloorSection(level)`.
- לכל פריט: `item.value = presetsByContext[ctxKey][level]`. אם המפתח חסר נופלים ל-`shunit_full` (1276).
- `reRenderItems = true` (אתחול, החלפת שכונה/מסלול): בונה מחדש את 11 הסליידרים. `false` (לחיצה על כפתור תרחיש): מעדכן ערכים במקום.
- קובע `slider-indexation` ל-3 / 5 / 6.5 ו-`slider-buffer` ל-10 / 15 / 15.
- אינו משנה: ותק, כסף פנוי, תקופה, ריבית, הכנסה.

`clearActivePresets()` (1257-1262): `currentPreset = null` וביטול הסימון בכל כפתורי התרחיש. נקרא בכל הזזה של סליידר פריט, `slider-upper-floor`, `slider-indexation`, `slider-buffer` (1196, 1670-1675). סליידרי הוותק והמימון אינם מבטלים תרחיש.

### 6.4 נוסחים מותנים במימון

`out-equity-allocation` (1447-1456):
- `b1EquityShortfall > 0`: "כל הסכום (X) מוקדש להון העצמי של סל 1, ועדיין חסרים Y • לסל 2 נשארים 0 ₪."
- אחרת אם `extraAppliedToB1 > 0`: "X למינימום סל 1 ← Y לסל 2 ← עודף Z להקטנת המשכנתא."
- אחרת: "X למינימום סל 1 ← Y לסל 2."

הלוואת פער (1478-1503):
- `gapLoanNeeded > 0` ו-`b1EquityShortfall > 0`: כותרת "הלוואה רגילה וקצרה (פער כולל: סל 1 + סל 2)", עם פירוק הסכום לסל 1 ולסל 2.
- `gapLoanNeeded > 0` בלי חוסר בסל 1: כותרת "הלוואה רגילה וקצרה (פער לסל 2)".
- `gapLoanNeeded === 0`: `gap-loan-row` מוסתר, `gap-covered-row` מוצג, עם אחד מ-3: `housingLoanNeeded === 0` - "העודף מכסה גם את כל המשכנתא (אין צורך במשכנתא או בהלוואה כלל)." / `extraAppliedToB1 > 0` - "העודף (X) מקטין עוד את המשכנתא. אין צורך בהלוואה נוספת." / אחרת - "אין צורך בהלוואה נוספת."

מצב עומס מול הכנסה (1524-1548), נבדק לפי הסדר:

| תנאי | צבע | טקסט |
|---|---|---|
| `combinedMonthly === 0` | emerald | אין צורך במשכנתא או בהלוואה - העסקה מכוסה מהכסף הפנוי. |
| `incomePct <= 30` | emerald | עומס סביר ביחס להכנסה. |
| `incomePct <= 38` | amber | לחוץ - יישאר פחות מרווח נשימה להוצאות שוטפות. |
| אחרת | rose | גבוה מאוד - שווה לבדוק בזהירות אם זה לא כבד מדי. |

### 6.5 אזהרות ב-`financing-warning-note` (1550-1556)
- `b1EquityShortfall > 0`: "אזהרה תזרימית: הכסף הפנוי לא מספיק כרגע אפילו להון העצמי המינימלי של 25% מסל 1 (חסרים X)..."
- אחרת אם `equity < 100000 && grandTotal > equity`: "שימו לב: בלי כסף פנוי מספק בצד, קשה מאוד לקבל אישור למשכנתא..."
- תמיד בסוף: "חשוב לדעת: הבנק לא נותן מראש כסף לרזרבת בלת"ם..."

### 6.6 ולידציה והגבלות
- `num-seniority` (1661-1668): NaN -> 0, מעל 20.16 -> 20.16, מתחת ל-0 -> 0. ההגבלה נכתבת רק לסליידר. שדה המספר עצמו לא מתוקן.
- `recalculateAll` מגביל שוב את הוותק ל-0..20.16 (1329-1330).
- כל קריאות `parseFloat` מגובות ב-`|| 0` או בברירת מחדל (1343, 1356-1357, 1415-1417, 1510).
- פס ההכנסה מוגבל ל-0-100 (1514). האחוז המוצג אינו מוגבל.
- `calculateMonthlyMortgage` מחזיר 0 עבור קרן לא חיובית (1303).

### 6.7 הסברי מסלול (tooltip) (1107-1158, 1681-1685)
- ריחוף על "?" מציג תצוגה מקדימה רק אם אין הסבר נעוץ. עזיבה מסתירה.
- לחיצה על "?" נועצת או משחררת. הסבר נעוץ מקבל כפתור "✕".
- לחיצה בכל מקום במסמך מחוץ ל-`#mode-tooltip-box` סוגרת הסבר נעוץ.
- החלפת שכונה או מסלול מאפסת את ההסבר.

---

## 7. תלויות חיצוניות והתנהגות ממשק לא מובנת מאליה

### 7.1 תלויות

| משאב | כתובת | שורה |
|---|---|---|
| Tailwind CSS (Play CDN, ללא נעילת גרסה, ללא SRI) | `https://cdn.tailwindcss.com` | 8 |
| preconnect | `https://fonts.googleapis.com`, `https://fonts.gstatic.com` (crossorigin) | 10-11 |
| Google Fonts: Heebo (300, 400, 500, 600, 700, 800), Inter (500, 600, 700), `display=swap` | `https://fonts.googleapis.com/css2?family=Heebo:wght@300;400;500;600;700;800&family=Inter:wght@500;600;700&display=swap` | 12 |

אין ספריות JS נוספות, אין קריאות רשת, אין שרת.

`tailwind.config` (14-32): `fontFamily.sans = ['Heebo', 'Inter', 'sans-serif']`, `fontFamily.num = ['Inter', 'Heebo', 'sans-serif']`, `colors.navy = { 900: '#0F172A', 800: '#1E293B', 700: '#334155' }`.

APIs של הדפדפן: `navigator.clipboard`, `window.isSecureContext`, `document.execCommand('copy')`, `window.print()`, `Number.prototype.toLocaleString('he-IL')`.

### 7.2 התנהגות ממשק
- **לחיצה על פס הסליידר חסומה** (47-60): `input[type="range"]` מקבל `pointer-events: none` ו-`touch-action: pan-y`. רק הידית (`::-webkit-slider-thumb`, `::-moz-range-thumb`) מקבלת `pointer-events: auto` ו-`touch-action: none` (62-98). רק גרירת הידית משנה ערך, ומגע על הפס גולל את העמוד. הקוד לא חוסם מקלדת.
- ידית: 26px, רקע `#0F172A`, מסגרת לבנה 3px. ב-hover/active: `scale(1.12)` ורקע `#0369A1`. למחלקה `amber-slider` ידית `#B45309` (110-115).
- המחלקה `.tabular-nums` הוגדרה מחדש ב-CSS כדי להחליף גם את הגופן ל-Inter (42-45).
- `html lang="he" dir="rtl"` (2).
- סרגל סיכום דביק עליון מוצג רק מתחת ל-`lg` (`lg:hidden`, שורה 179). לפי ההערה בשורה 178 זה נועד למנוע התנגשות עם ה-badge של Netlify.
- העמודה השמאלית דביקה בדסקטופ (`lg:sticky lg:top-6`, שורה 435).
- הדפסה (125-135): `.no-print` מוסתר (בורר שכונה, תרחישים, סרגל נייד, כפתורי פעולה, מעבר מהיר, כפתורי "?"), רקע לבן, `.print-break-avoid` מונע שבירת כרטיס.
- אנימציה `fadeSlideIn` 0.18s לתיבת ההסבר (117-123).
- כרטיסי המסלול הם `div` עם `role="button"` ו-`tabindex="0"`, מגיבים ל-Enter ולרווח (1053-1061).
- אתחול (1688-1692): `initApp` רץ ב-`DOMContentLoaded` או מיד אם המסמך כבר נטען. `initApp` (1649-1686) קורא ל-`renderNeighborhoodAndModes()` ואז `applyPreset('realistic', true)` ורושם מאזינים.

---

## 8. נקודות שבירות / דברים לשים לב אליהם בהמשך פיתוח

### 8.1 ערכים כפולים ב-HTML וב-JS
1. **20.16 ו-60,000 כתובים כטקסט** בנוסף לקבועים (698-699): שורות 248, 264, 285, 689, מאפייני `max="20.16"` ב-262 ו-268, וטקסט ההעתקה בשורה 1617. שינוי הקבוע לא יעדכן אותם.
2. **"7 שנים, 7% ריבית" כתוב כטקסט** בשורות 626, 1486, 1489, 1613, ולא נגזר מ-`SHORT_LOAN_YEARS` / `SHORT_LOAN_RATE` (703-704).
3. **"25%" כתוב כטקסט** בשורות 581 ו-611. רק `val-b1-equity-pct` (1424), האזהרה (1552) וטקסט ההעתקה (1626) נגזרים מ-`B1_MIN_EQUITY_PCT`.
4. **כל ערכי הפלט ההתחלתיים כתובים ב-HTML** (למשל 183, 187, 252, 273, 277, 281, 301, 335, 353, 371, 384, 404, 446, 452-456, 466-494, 536, 546, 553, 577, 606, 617, 619, 626, 629, 642, 647, 668, 671) ונדרסים מיד. אם JS נכשל הם נשארים מוצגים כאילו הם תוצאה. שניים מהם כבר אינם תואמים לחישוב בברירת המחדל: `out-monthly-payment` / `mobile-monthly` סטטי 11,144 (642, 187) מול 11,143 מחושב, ו-`out-total-interest` סטטי 549,095 (647) מול 549,020 מחושב.
5. **ברירות מחדל כפולות**: `value` של סליידרים ב-HTML (319, 387, 407) מול `presets` ו-`indexPresets` / `bufferPresets` (1291-1292). `item.value` במערכים (למשל 814, 835) מול `presetsByContext.shunit_full.realistic`. ערכי הגיבוי `20`, `5.3`, `22000` (1416, 1417, 1510) מול `value` ב-HTML (592, 599, 658).
6. **תווית המקסימום של קומה א' שונה בין HTML ל-JS**: ב-HTML "תלוי מכרז קבלן וגודל קומה (עד 430 אש"ח)" (317), ב-JS "תלוי מכרז ושינויים (עד ...)" (1218).
7. **תיאורי הסלים ב-HTML** (538, 548) כתובים ידנית ואינם נגזרים משיוך הסלים בקוד (1402, 1406).

### 8.2 עיגול ועיצוב לא עקביים
8. **החזרים חודשיים לא מעוגלים לפני חיבור** (1470). כל אחד מעוגל בנפרד בהצגה (1474, 1491, 1505), ולכן משכנתא + הלוואה המוצגים יכולים להיות שונים ב-1 ₪ מהסה"כ המוצג. זה קורה כבר בברירת המחדל: 4,718 + 6,426 מוצגים, אבל הסה"כ המוצג הוא 11,143 (מחושב: 4,717.54 + 6,425.78 = 11,143.32). כך גם ב-`combinedInterest`.
9. **אחוז ההכנסה מוצג מעוגל אבל הסף נבדק על הערך הלא מעוגל** (1521 מול 1530, 1536). למשל 30.4% יוצג "30%" עם מצב "לחוץ".
10. **עיצוב שנים לא אחיד**: `out-missing-years` (1338) ו-`num-seniority` (1657) מסירים רק `.00`, ואילו תג הוותק (1374) וטקסט ההעתקה (1591) מסירים גם אפס אחרון. ערך כמו 8.5 יוצג "8.50" במקום אחד ו-"8.5" באחר.

### 8.3 ותק: שדה מספר מול סליידר
11. **`step` שונה**: `num-seniority` ב-0.1 (262), `slider-seniority` ב-0.16 (268). ערך שמוקלד בשדה מועתק לסליידר (1666) והחישוב קורא מהסליידר (1328), כך שהערך בפועל הוא מה שהסליידר מחזיר אחרי הצמדה לצעד שלו, והשדה ממשיך להציג את מה שהוקלד. ההצמדה עצמה היא התנהגות דפדפן, לא נבדקה בהרצה.
12. **שדה המספר לא מתוקן אחרי הגבלה** (1661-1668): הקלדת ערך מעל 20.16 או מתחת ל-0 מגבילה רק את הסליידר.

### 8.4 התנהגות שעלולה להפתיע
13. **החלפת שכונה או מסלול דורסת כיוון ידני**: אחרי כיוון ידני `currentPreset` הוא `null` (1258), ולכן `applyPreset(currentPreset || 'realistic', true)` (1244, 1254) מחזיר את כל 11 הפריטים, קומה א', ההצמדה והבלת"מ ל-`realistic` ומסמן אותו כפעיל.
14. **לחיצה על תרחיש דורסת גם הצמדה ובלת"מ** (1293-1294), לא רק את סעיפי העלות.
15. **כל `riskTotal` משויך לסל 2** (1407), כולל ההצמדה שמחושבת על רכיבי סל 1 (1359). ההצמדה לא כוללת את שדרוגי סל 1 (`tiling_bath`, `aluminum`, `tenant_changes`). לא ברור מהקוד אם זו כוונה.
16. **שיוך הסלים מקודד לפי מחרוזות id** (1402, 1406). פריט חדש ב-`upgradeItems` שלא יתווסף לאחת הרשימות ייכנס ל-`grandTotal` אבל לא לאף סל, ושורת הבדיקה (1411-1412) תציג סכום שונה מהסה"כ למרות הטקסט "זהה".
17. **תווית האמצע של סליידר ההכנסה** "27,000 ₪" (661) אינה אמצע הטווח 10,000-45,000 (27,500, מחושב). תווית "15%" באמצע סליידר הבלת"מ (410) אינה אמצע הטווח 5-20.
18. **טווחי min/max של הפריטים קבועים לכל ההקשרים** (למשל 812-813), בעוד ערכי התרחיש משתנים לפי הקשר. ערך תרחיש חדש מחוץ לטווח ייחתך על ידי הסליידר, אבל `item.value` (1277) יישאר הערך הלא חתוך וישמש בחישוב.

### 8.5 קוד מת או לא בשימוש
19. `colors.navy` ו-`fontFamily.num` ב-`tailwind.config` (20, 23-27) - אין שימוש במחלקות `navy` או `font-num` בקובץ.
20. ה-ids `upper-floor-heading` (296), `upper-floor-subheading` (297), `mandatory-subtitle` (331) אינם נקראים מ-JS. הכותרת "גמרים לקומה א' (מתקבלת כמעטפת)" נשארת גם במסלולים ללא גמר.
21. `cfg.id` (713, 745) אינו נקרא בשום מקום.
22. ענף `monthlyRate === 0` (1307-1309) לא ניתן להגעה מהממשק: מינימום הריבית 4.0 (599), `|| 5.3` (1417), ו-`SHORT_LOAN_RATE` הוא 7.0.
23. ענף `grandTotal <= 0` (1392-1396) ו-`netIncome > 0 ? ... : 0` (1513) לא ניתנים להגעה: סכום המינימום של סעיפי החובה חיובי (מינימום מטבח 35000), ומינימום ההכנסה 10000 עם `|| 22000`.
24. הגיבוי `|| item.presetsByContext.shunit_full` (1276) לא מופעל בתצורה הנוכחית - לכל פריט יש את כל 5 המפתחות. אם יתווסף מסלול חדש בלי מפתח, הוא יקבל בשקט את ערכי השונית.

### 8.6 תשתית
25. **Tailwind נטען מ-Play CDN** (8) בלי גרסה נעולה ובלי SRI. העיצוב כולו תלוי בזמינות ה-CDN ובגרסה שהוא מגיש.
26. **אין שמירת מצב** - אין `localStorage` ואין פרמטרים ב-URL. רענון מאפס את כל הקלט.
27. **שגיאות חישוב נבלעות**: `recalculateAll` עטוף ב-`try/catch` שכותב רק ל-console (1557-1559). במקרה של שגיאה המסך נשאר עם ערכים חלקיים או ישנים בלי הודעה למשתמש.
28. **HTML מוזרק דרך `innerHTML`** ממחרוזות התצורה (`title`, `desc`, `sizeNote`, `note`, `shellNotice`, `tooltipText`, `label` - שורות 1067-1083, 1122-1135, 1173-1189, 1219, 1223). כרגע כל המחרוזות קבועות בקוד. אם התצורה תגיע ממקור חיצוני יידרש חיטוי.
