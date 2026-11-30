# Messy-complaint evaluation

120 hand-written complaints in Hindi, Hinglish, English and code-mixed text (`messy_complaints.jsonl`), written without reference to the parser's keyword lists.

| | Offline | Claude |
|---|---|---|
| Category correct | 68% | 100% |
| Locality correct | 95% | 100% |
| Water-quality report detected (recall) | 76% | 100% |
| Water-quality flags that are right (precision) | 90% | 100% |
| Quality reports usable by the detector (right type + right place) | 32/45 | 45/45 |
| “Closed without a fix” correct | 90% | 99% |

**Category accuracy by language**

| Language | Offline | Claude |
|---|---|---|
| en | 89% | 100% |
| hi | 64% | 100% |
| hinglish | 57% | 100% |
| mixed | 78% | 100% |

Claude model: `claude-opus-5-5`, 120 calls, 6,703 input and 4,614 output tokens (222,840 input tokens read from cache).

<details><summary>Offline mistakes (42)</summary>

| id | text | expected | got |
|---|---|---|---|
| m009 | jab se nal se badbu wala aa raha hai tab se ghar me sabko dast lag gaye, rajwade ke paas wali gali | illness / rajwada | illness / unknown |
| m011 | lagta h pipeline kahi tooti h kyuki nal me nala ka pani aa rha hai, badbu se ulti aane jaisa lagta h. kalani nagar | contamination / kalani_nagar | illness / kalani_nagar |
| m013 | Teen din se water supply nahi hai, complaint close kar di bina pani aaye. Scheme 54 | no_supply / unknown | other / unknown |
| m014 | Water supplied this morning had small red worms visible in a glass. Annapurna road near the temple. Many families affected. | contamination / annapurna | other / annapurna |
| m015 | pani aata to h par patli dhaar, motor lagaye bina nahi chadta. bengali square | low_pressure / bengali_square | other / bengali_square |
| m018 | gnda pani gnda pani gnda pani 😡😡 kitni baar complaint kare koi nahi aata musakhedi | contamination / musakhedi | other / musakhedi |
| m019 | सड़क पर नाली का गंदा पानी भरा है, बदबू से जीना मुश्किल। पलासिया | sewer_overflow / palasia | contamination / palasia |
| m026 | Mera beta 3 din se stomach infection se pareshan, doctor ne bola paani ubaal ke pilao, but problem toh supply mein hai na. Bengali Square ke paas | illness / bengali_square | other / bengali_square |
| m030 | nal ke pani me baal aur kachra aa raha h ek baar check to karlo malharganj wale area me | contamination / malharganj | garbage / malharganj |
| m038 | सीवर का पानी सोसाइटी गेट के सामने भर रहा है, जेटिंग मशीन भेज दीजिए | sewer_overflow / unknown | other / unknown |
| m039 | पानी नहीं आ रहा | no_supply / unknown | other / unknown |
| m040 | जूनी इंदौर में सीवरेज लाइन फूट गई है, सड़क पर गंदगी बह रही है | sewer_overflow / juni_indore | other / juni_indore |
| m043 | नल में पानी की धार बहुत कमज़ोर है, बूंद बूंद आता है | low_pressure / unknown | other / unknown |
| m044 | टंकी के पास वाली लाइन से पानी रिस रहा है, सुखलिया | leakage / sukhliya | other / sukhliya |
| m045 | kachre ka dher pani ki tanki ke paas, bahut badbu 🤢 musakhedi | garbage / musakhedi | contamination / musakhedi |
| m046 | Zero supply today in Khajrana area. Tankers being sold privately at Rs 500. Shame. | no_supply / khajrana | other / khajrana |
| m052 | valve se pani tapak raha h din raat, kab thik karoge? malhargunj | leakage / malharganj | other / unknown |
| m053 | पानी में झाग और केमिकल जैसी गंध है, पीने लायक नहीं। बंगाली चौराहा के पीछे वाली कॉलोनी | contamination / bengali_square | other / bengali_square |
| m054 | अन्नपूर्णा नगर में 'मेंटेनेंस' के नाम पर दो दिन से पानी बंद है, कोई पूर्व सूचना नहीं दी गई | no_supply / annapurna | other / annapurna |
| m055 | पीने के पानी में सीवर का पानी मिल रहा है, मोहल्ले में सबके घर यही हाल है। रजवाड़ा के पीछे | contamination / rajwada | other / unknown |
| m060 | पाइप फूटा पड़ा है, पानी बर्बाद हो रहा है, पहले भी शिकायत की थी बंद कर दी बिना सुधार के। परदेशीपुरा | leakage / pardeshipura | other / pardeshipura |
| m062 | dustbin overflow ho raha h palasia market me | garbage / palasia | sewer_overflow / palasia |
| m063 | हमारे घर में नल से काले रंग का पानी आ रहा है जैसे उसमें तेल मिला हो, विजय नगर स्कीम 54 के पास | contamination / vijay_nagar | other / vijay_nagar |
| m064 | गली नंबर 3 में मंदिर के पास चेंबर उफन रहा है, पूरा गंदा पानी सड़क पर | sewer_overflow / unknown | contamination / unknown |
| m065 | bhai road pe pani hi pani, nal ka nahi gutter ka 🤢 vijay nagar | sewer_overflow / vijay_nagar | other / vijay_nagar |
| m069 | paani kala hai | contamination / unknown | other / unknown |
| m070 | Pipeline burst ho gayi Bengali chouraha pe, traffic jam bhi ho raha hai paani ki wajah se | leakage / bengali_square | leakage / unknown |
| m072 | main road pe pipeline phat gayi h hazaro litre pani beh rha h, pani saaf hai par barbaad ho raha. navlakha | leakage / navlakha | other / navlakha |
| m076 | बिजली का खंभा झुका हुआ है और लाइट बंद है | streetlight / unknown | other / unknown |
| m078 | naali chok h pani beh rha road pe 😤 | sewer_overflow / unknown | other / unknown |
| m082 | low preshar ki problem h roz ki mhow naka ke paas | low_pressure / unknown | other / unknown |
| m084 | ड्रेनेज चोक है, घरों में नाली का पानी घुस रहा है, कई घर प्रभावित। खजराना | sewer_overflow / khajrana | other / khajrana |
| m088 | Supply time pe pani aata hai but itna low force ki tank bharta hi nahi, Bhawarkua area | low_pressure / bhawarkua | other / bhawarkua |
| m090 | Hamare area mein supply ka water ekdum ganda aur oily hai, already 2 complaints closed without action. Rajendra ngr | contamination / rajendra_nagar | contamination / unknown |
| m101 | pani bahut dheere aata h, ek balti bharne me aadha ghanta. malharganj | low_pressure / malharganj | other / malharganj |
| m103 | nal me hawa aa rhi h bas pani nahi 😂 wah | no_supply / unknown | other / unknown |
| m106 | bhaiya nal khola to pehle 10 min tak bilkul kaala pani aata hai fir thoda saaf, roz ka hai ye. pardesipura | contamination / pardeshipura | other / pardeshipura |
| m107 | gutter ka dhakkan khula h aur pura kala pani road pe aa gaya, gadi fisal rahi h. annapurna | sewer_overflow / annapurna | contamination / annapurna |
| m111 | Yeh kaisa paani supply ho raha hai 🙄 gutter water aur drinking water same lag raha hai. Banganga sector 2 | contamination / banganga | other / banganga |
| m112 | nall me gnda pani aa rha h bdbu marta hai pura kala kala sa sudama ngr | contamination / sudama_nagar | other / unknown |
| m114 | light nahi jalti raat ko, bhagirathpura main gali, pehle bhi bola tha kuch nahi hua | streetlight / bhagirathpura | other / bhagirathpura |
| m117 | नल सूखे पड़े हैं, टैंकर भी नहीं आया, बहुत परेशानी है। बाणगंगा | no_supply / banganga | other / banganga |

</details>

<details><summary>Claude mistakes (0)</summary>

| id | text | expected | got |
|---|---|---|---|

</details>
