# BudgetAPI - שליטה בפרמטרים מקוד

האובייקט `window.BudgetAPI` זמין אחרי טעינת העמוד. כל הפעולות סינכרוניות, מעדכנות את המסך, ומחזירות עותק של הנתונים (שינוי האובייקט המוחזר לא משפיע על המחשבון).

גרסה: `BudgetAPI.version` (זהה ל-`APP_VERSION` שמוצג בתחתית העמוד ונכתב לקובץ הייצוא).

## מפתחות הפרמטרים

| מפתח | משמעות | יחידה |
|---|---|---|
| `seniority` | שנות ותק | שנים |
| `upperFloor` | גמרים קומה א' (הטווח תלוי בשכונה ובמסלול) | ₪ |
| `indexation` | הצמדה למדד | % |
| `buffer` | רזרבת בלת"ם | % |
| `equity` | כסף פנוי בצד | ₪ |
| `years` | תקופת המשכנתא | שנים |
| `rate` | ריבית משכנתא | % |
| `income` | הכנסה נטו חודשית | ₪ |
| `kitchen`, `ac`, `yard`, `pergola` | עלויות הכרחיות | ₪ |
| `carpentry`, `tiling_bath`, `aluminum`, `electric`, `tenant_changes`, `appliances_move`, `pro_guidance` | שדרוגים וליווי | ₪ |

כל ערך מוגבל לטווח של הפרמטר ומעוגל ל-0.01. הטווחים והערכים הנוכחיים: `BudgetAPI.listParams()`.

## פרמטרים

```js
BudgetAPI.listParams()            // [{ key, label, unit, min, max, sliderStep, resolution, value }, ...]
BudgetAPI.get('rate')             // 5.3
BudgetAPI.set('rate', 5.37)       // מחזיר את הערך שנקבע בפועל (אחרי הגבלה לטווח): 5.37
BudgetAPI.set('rate', 99)         // 7.5 - מוגבל למקסימום
BudgetAPI.setMany({ equity: 500000, years: 17.5, kitchen: 61234.56 })
```

- `set` ו-`setMany` זורקים `Error` על מפתח לא מוכר או ערך שאינו מספר סופי.
- `setMany` בודק את כל המפתחות והערכים לפני שמשהו משתנה, ומבצע חישוב אחד בסוף.
- שינוי של `upperFloor`, `indexation`, `buffer` או של סעיף עלות מבטל את סימון התרחיש המהיר (כמו גרירה ידנית).

## שכונה, מסלול ותרחיש מהיר

```js
BudgetAPI.listNeighborhoods()     // [{ id, name, defaultMode, modes: [{ id, label }] }]
BudgetAPI.setNeighborhood('hayam')// עובר למסלול ברירת המחדל של השכונה
BudgetAPI.setMode('reduced')      // מסלול של השכונה הנוכחית
BudgetAPI.listPresets()           // ['minimal', 'realistic', 'upgraded']
BudgetAPI.applyPreset('upgraded') // דורס סעיפי עלות, קומה א', הצמדה ובלת"ם
```

בהחלפת שכונה או מסלול: אם תרחיש מהיר פעיל, הוא מוחל מחדש להקשר החדש. אם היו כיוונים ידניים, הסעיפים שכוונו נשמרים (בתוך הטווח) והשאר מתעדכנים לפי התרחיש האחרון.

## מצב ותוצאות

```js
const state = BudgetAPI.getState()
// { neighborhood, mode, preset, basePreset, values: { <key>: number }, edited: [<key>] }

BudgetAPI.setState(state)         // מקבל גם מצב חלקי; ערכים חסרים מושלמים מהתרחיש
BudgetAPI.getResults()            // תוצאות החישוב האחרון
BudgetAPI.compute(state)          // חישוב למצב כלשהו בלי לשנות את המסך
BudgetAPI.getConstants()          // MAX_SENIORITY_YEARS, POINT_VALUE_NIS, ...
```

שדות עיקריים בתוצאות: `grossTotal` (עלות מלאה לפני חלק הקיבוץ), `kibbutzShare` (זכאות הוותק), `grandTotal` (נותר למשפחה להשלים, שווה ל-`grossTotal - kibbutzShare`), `equityUsed`, `loansTotal` (סכומם שווה ל-`grandTotal`), `seniorityCost`, `upperFloorCost`, `mandatoryTotal`, `upgradesTotal`, `indexationCost`, `bufferCost`, `riskTotal`, `basket1Total`, `basket2Total`, `b1RequiredEquity`, `housingLoanNeeded`, `gapLoanNeeded`, `housingMonthly`, `gapMonthly`, `combinedMonthly`, `combinedInterest`, `incomePct`, `incomeStatus` (`none` / `ok` / `tight` / `high`).

`setState` ו-`compute` זורקים `Error` על שכונה או מסלול לא מוכרים.

## תרחישים והשוואה

```js
const sc = BudgetAPI.scenarios.save('ריאלי שונית')  // שומר את המצב הנוכחי: { id, name, state }
BudgetAPI.scenarios.list()
BudgetAPI.scenarios.load(sc.id)                      // טוען את התרחיש למחשבון
BudgetAPI.scenarios.rename(sc.id, 'שם חדש')
BudgetAPI.scenarios.remove(sc.id)                    // true אם נמחק
BudgetAPI.scenarios.clear()
BudgetAPI.scenarios.compare()                        // [{ id, name, state, results }]
BudgetAPI.showTab('compare')                         // או 'calculator'
```

התוצאות בהשוואה מחושבות מחדש מהמצב השמור, לפי הקבועים הנוכחיים בקוד. רשימת התרחישים נשמרת גם ב-`localStorage` של הדפדפן; המצב הנוכחי של המחשבון לא נשמר שם.

## ייצוא וטעינה

```js
const data = BudgetAPI.exportData()  // אותו אובייקט שנכתב לקובץ
BudgetAPI.exportToFile()             // מוריד shunit-hayam-budget-YYYY-MM-DD.json
BudgetAPI.importData(data)           // { scenarios: <count>, stateRestored: boolean }
```

מבנה הקובץ:

```json
{
  "app": "shunit-hayam-budget",
  "appVersion": "2.1.0",
  "formatVersion": 1,
  "exportedAt": "2026-12-20T18:00:00.000Z",
  "current": { "neighborhood": "shunit", "mode": "full", "preset": "realistic", "basePreset": "realistic", "values": {}, "edited": [] },
  "scenarios": [ { "id": "sc_...", "name": "...", "state": {} } ]
}
```

`importData` מחליף את רשימת התרחישים ואת המצב הנוכחי. הנתונים נבדקים במלואם לפני שמשהו משתנה: קובץ עם `app` שגוי, `formatVersion` גבוה מהנתמך, או תרחיש עם שכונה או מסלול לא מוכרים זורק `Error` ולא משנה דבר. ערכים מחוץ לטווח מוגבלים לטווח.

## האזנה לשינויים

```js
const off = BudgetAPI.onChange((state, results) => {
  console.log(results.grandTotal, results.combinedMonthly)
})
off()  // ביטול הרישום
```

הפונקציה נקראת אחרי כל חישוב מחדש, מכל מקור (גרירה, הקלדה, API, טעינת קובץ). שגיאה בתוך הפונקציה נכתבת ל-console ולא עוצרת את המחשבון.
