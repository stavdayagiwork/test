// Strengthen / stretch exercises and "signs when chronically tight" per muscle,
// from Jarmey, The Concise Book of Muscles, 4th ed. (page = the muscle's entry).
// Exercise NAMES only (en = the book's name, he = our translation); the book's
// instructions and illustrations are not reproduced. Dosage is not given by the
// book and is therefore not shown.
// `tight` = short Hebrew paraphrase of the book's "common problems" line.
// This is the book's clinical opinion, not a graded referral pattern.

const x = (en, he) => ({ en, he });

export const ACTIONS = {
  scm: {
    strengthen: [x('Isometric neck flexion exercise', 'כפיפת צוואר איזומטרית')],
    stretch: [x('Rotation neck stretch', 'מתיחת צוואר בסיבוב'), x('Side flexion neck stretch', 'מתיחת צוואר בהטיה לצד')],
    tight: 'כאב ראש וכאב צוואר',
  },
  'trap-upper': {
    strengthen: [x('Standing dumbbell press', 'לחיצת משקולות בעמידה'), x('Lateral dumbbell raises', 'הרמות צד עם משקולות')],
    stretch: [x('Rotation stretch', 'מתיחה בסיבוב'), x('Lateral neck stretch', 'מתיחת צוואר לצד'), x('Upper back stretch', 'מתיחת גב עליון')],
    tight: 'סיבים עליונים: כאב או נוקשות בצוואר, כאבי ראש',
  },
  'trap-midlower': {
    strengthen: [x('Prone lifts (middle fibers)', 'הרמות בשכיבה על הבטן (סיבים אמצעיים)'), x('Lateral dumbbell raises', 'הרמות צד עם משקולות')],
    stretch: [x('Upper back stretch', 'מתיחת גב עליון')],
  },
  'levator-scapulae': {
    strengthen: [x('Shrugs with dumbbells', 'משיכות כתפיים עם משקולות'), x('Upright rowing', 'חתירה זקופה')],
    stretch: [x('Seated neck stretch', 'מתיחת צוואר בישיבה')],
    tight: 'כאב או נוקשות בצוואר, כאבי ראש',
  },
  deltoid: {
    strengthen: [x('Arm raise with resistance band', 'הרמת יד עם גומייה'), x('Lateral dumbbell raises', 'הרמות צד עם משקולות'), x('Side plank', 'פלאנק צידי')],
    stretch: [x('Extended arms shoulder stretch', 'מתיחת כתפיים בידיים ישרות'), x('Parallel-arm shoulder stretch', 'מתיחת כתף ביד מקבילה')],
  },
  infraspinatus: {
    strengthen: [x('Shoulder lateral rotation with resistance band', 'סיבוב חיצוני של הכתף עם גומייה'), x('Shoulder lateral rotation with weights', 'סיבוב חיצוני של הכתף עם משקולת'), x('Isometric shoulder lateral rotation', 'סיבוב חיצוני איזומטרי')],
    stretch: [x('Hand behind back stretch', 'מתיחה ביד מאחורי הגב')],
  },
  'teres-major': {
    strengthen: [x('Pull-overs', 'פולאובר'), x('Pull down with resistance band', 'משיכה למטה עם גומייה')],
    stretch: [x('Parallel-arm shoulder stretch', 'מתיחת כתף ביד מקבילה'), x('Kneeling reach stretch', 'מתיחת הושטה בכריעה')],
  },
  latissimus: {
    strengthen: [x('Lat pull-downs', 'פולי עליון'), x('Pull-overs', 'פולאובר'), x('Resistance band rowing', 'חתירה עם גומייה')],
    stretch: [x('Lat stretch', 'מתיחת רחב הגב'), x('Back stretch', 'מתיחת גב')],
  },
  'pec-major': {
    strengthen: [x('Wall press-ups', 'שכיבות סמיכה על קיר'), x('Seated dips', 'מקבילים בישיבה')],
    stretch: [x('Wall-assisted chest stretch', 'מתיחת חזה בעזרת קיר')],
    tight: 'כתפיים מעוגלות, הגבלה בסיבוב חיצוני ובהרחקה, עלול להוביל לצביטה בכתף',
  },
  'serratus-anterior': {
    strengthen: [x('Press-ups', 'שכיבות סמיכה'), x('Kneeling press-ups', 'שכיבות סמיכה על הברכיים'), x('Forearm plank', 'פלאנק על האמות')],
    stretch: [x('Chair stretch', 'מתיחה בעזרת כיסא')],
  },
  biceps: {
    strengthen: [x('Biceps curls', 'כפיפות מרפק עם משקולת'), x('Biceps curl with resistance band', 'כפיפות מרפק עם גומייה')],
    stretch: [x('Reverse shoulder stretch', 'מתיחת כתף הפוכה'), x('Kneeling reverse shoulder stretch', 'מתיחת כתף הפוכה בכריעה')],
  },
  triceps: {
    strengthen: [x('Press-ups hand close', 'שכיבות סמיכה בידיים צמודות'), x('Seated dips', 'מקבילים בישיבה'), x('Arms overhead elbow extension', 'יישור מרפקים מעל הראש')],
    stretch: [x('Overhead triceps stretch', 'מתיחת תלת-ראשי מעל הראש')],
  },
  'forearm-flexors': {
    strengthen: [x('Wrist curls', 'כפיפות שורש כף היד'), x('Isometric wrist and finger flexion', 'כפיפה איזומטרית של שורש היד והאצבעות')],
    stretch: [x('Assisted stretch into wrist extension', 'מתיחה מסויעת ליישור שורש היד'), x('Stretch for wrist and finger flexors', 'מתיחת כופפי שורש היד והאצבעות')],
    tight: 'מרפק גולפאי, תסמונת התעלה הקרפלית',
  },
  'forearm-extensors': {
    strengthen: [x('Wrist extension with hand weights', 'יישור שורש היד עם משקולת'), x('Isometric wrist extension', 'יישור שורש יד איזומטרי')],
    stretch: [x('Palm-down wrist stretch', 'מתיחת שורש יד בכף יד כלפי מטה')],
  },
  'rectus-abdominis': {
    strengthen: [x('Abdominal hold', 'החזקת בטן'), x('Reverse sit up', 'כפיפת בטן הפוכה'), x('Swiss ball crunch', 'כפיפת בטן על כדור פיזיו')],
    stretch: [x('Rising stomach stretch', 'מתיחת בטן בהרמה'), x('Abdominal stretch', 'מתיחת בטן')],
  },
  'ext-oblique': {
    strengthen: [x('Oblique crunches', 'כפיפות בטן אלכסוניות'), x('Side bends', 'כפיפות צד'), x('Hip twist', 'סיבוב אגן')],
    stretch: [x('Seated twist', 'פיתול בישיבה'), x('Seated side stretch', 'מתיחת צד בישיבה')],
  },
  'erector-spinae': {
    strengthen: [x('Back extension', 'יישור גב'), x('Swiss ball back extension', 'יישור גב על כדור פיזיו'), x('Seated back extension', 'יישור גב בישיבה')],
    stretch: [x('Back arch stretch', 'מתיחת קשת הגב'), x('Lumbar flexion stretch', 'מתיחה בכפיפה מותנית')],
  },
  'gluteus-medius': {
    strengthen: [x('Clam', 'צדפה'), x('Side lifts from block', 'הרמות צד מבלוק'), x('Resistance band abduction side steps', 'צעדי צד עם גומייה')],
    stretch: [x('Knee-up rotation stretch', 'מתיחה בסיבוב עם ברך מורמת'), x('Lying cross-over-knee stretch', 'מתיחה בשכיבה עם ברך מוצלבת')],
    tight: 'חוסר איזון באגן, כאב בירכיים, בגב התחתון ובברכיים',
  },
  'gluteus-maximus': {
    strengthen: [x('Isometric glute squeeze', 'כיווץ עכוז איזומטרי'), x('Shoulder bridge', 'גשר'), x('Prone lying knee lift', 'הרמת ברך בשכיבה על הבטן')],
    stretch: [x('Lying foot-over-knee stretch', 'מתיחה בשכיבה עם כף רגל על הברך'), x('Lying cross-over-knee stretch', 'מתיחה בשכיבה עם ברך מוצלבת')],
    tight: 'חוסר איזון באגן, כאב בירכיים, בגב התחתון ובצד החיצוני של הברך',
  },
  tfl: {
    strengthen: [x('Lying lateral leg raise', 'הרמת רגל לצד בשכיבה'), x('Resistance band abduction side steps', 'צעדי צד עם גומייה')],
    stretch: [x('Lying cross-over-knee stretch', 'מתיחה בשכיבה עם ברך מוצלבת'), x('Standing TFL stretch', 'מתיחת TFL בעמידה')],
    tight: 'חוסר איזון באגן, כאב בירכיים, בגב התחתון ובצד החיצוני של הברך',
  },
  quadriceps: {
    strengthen: [x('Straight leg raise', 'הרמת רגל ישרה'), x('Wall slide isometric quads', 'החלקה על קיר איזומטרית'), x('Squats with weights', 'סקוואט עם משקולות')],
    stretch: [x('Kneeling quads stretch', 'מתיחת ארבע-ראשי בכריעה'), x('Standing quads stretch', 'מתיחת ארבע-ראשי בעמידה')],
    tight: 'כאב בגב התחתון, כאב או חוסר יציבות בברך, כאב בקדמת הברך',
  },
  adductors: {
    strengthen: [x('Lying hip adduction', 'קירוב ירך בשכיבה'), x('Resistance band adduction', 'קירוב עם גומייה')],
    stretch: [x('Leg-out adductor stretch', 'מתיחת מקרבים ברגל מושטת'), x('Sitting adductor stretch', 'מתיחת מקרבים בישיבה')],
    tight: 'מתיחות במפשעה',
  },
  hamstrings: {
    strengthen: [x('Prone leg lift', 'הרמת רגל בשכיבה על הבטן'), x('Prone knee bend', 'כפיפת ברך בשכיבה על הבטן'), x('Resistance band leg extensions', 'יישור רגל עם גומייה')],
    stretch: [x('Lying hamstring stretch', 'מתיחת המסטרינג בשכיבה'), x('Standing hamstring stretch', 'מתיחת המסטרינג בעמידה')],
    tight: 'כאב בגב התחתון, כאב בברך, הגבלה באורך הצעד',
  },
  'tibialis-anterior': {
    strengthen: [x('Dorsiflexion with resistance band', 'כפיפה גבית עם גומייה'), x('Inversion with resistance band', 'היפוך כף רגל פנימה עם גומייה')],
    stretch: [x('Cross-over shin stretch', 'מתיחת שוק ברגל מוצלבת'), x('Kneeling stretch', 'מתיחה בכריעה')],
  },
  gastrocnemius: {
    strengthen: [x('Calf raises', 'עליות על קצות האצבעות'), x('Single leg calf raise', 'עליות על רגל אחת')],
    stretch: [x('Heel-back calf stretch', 'מתיחת תאומים בעקב לאחור'), x('Heel-drop calf stretch', 'מתיחת תאומים בהורדת עקב')],
    tight: 'שוקיים או גיד אכילס תפוסים וכואבים',
  },
  soleus: {
    strengthen: [x('Calf raises', 'עליות על קצות האצבעות'), x('Bent knee calf isometric', 'סוליאוס איזומטרי בברך כפופה')],
    stretch: [x('Soleus stretch', 'מתיחת סוליאוס')],
    tight: 'שוקיים או גיד אכילס תפוסים וכואבים',
  },
};

export const ACTIONS_SOURCE = 'jarmey';
