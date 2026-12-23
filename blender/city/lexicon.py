"""Every invented name in Shinko. A shop is (trade, language, name); a name is dealt once and never again.
Names are composed the way real ones are: 'colour + animal', 'the X of the Y', family name + trade, lucky two-character pairs."""
import random
R = random.Random(2077)
sp = str.split
# ------------------------------------------------------------------ Japanese
JC, JA = sp('赤 青 白 黒 金 銀 紫 緑'), sp('猫 鯨 狐 狼 兎 燕 鷺 鹿 蝶 猿 鯉 狸 熊 蛍 鴉 梟 鯱 蜂 羊 鶴')
J_ANIMAL = [a+b for a in JC for b in JA if a+b not in ('白熊', '黒鶴', '金魚')]+['三毛猫', '眠り猫', '招き猫', '夜鷹', '千鳥', '雷鳥', '人魚', '海星', '海月', '飛魚', '河童', '海坊主', '風神', '雷神', '山猫', '野良犬']
J_NO = [f'{a}の{b}' for a in sp('月 星 森 海 風 雨 夜 港 橋 坂 裏庭 屋根 霧 駅 冬 雪 雲 鐘 船 屋上 路地 運河 夏 秋 春 電車 工場 虹 川 島') for b in sp('灯 音 宿 台所 椅子 窓 階段 手紙 本棚 匙 時計 鍵 猫 庭 切符 糸 椀 器 傘 梯子 靴 絵 毛布 電話 地図 鏡 砂糖 笛 箱 瓶 友人 靴下')]
J_NO += [a+b for a in sp('小さな 青い 古い 静かな 遠い 白い 丸い 赤い 黄色い 大きな 眠たい 懐かしい') for b in sp('灯 宿 台所 椅子 窓 階段 手紙 本棚 匙 時計 鍵 猫 庭 切符 椀 器 傘 靴 絵 毛布 電話 地図 鏡 笛 箱 瓶 友人 靴下 鳥 魚 駅 橋 屋根 船 島')]
J_POEM = sp('月夜 潮騒 黒潮 海鳴り 夕凪 朝霧 夜長 花火 狐火 灯籠 篝火 木漏れ日 時雨 五月雨 夕立 薄明 宵闇 残照 朧月 星屑 流星 銀河 天の川 有明 暁 黄昏 陽炎 蜃気楼 初雪 名残雪 霜夜 氷雨 春雷 雪洞 風鈴 万華鏡 水琴 羅針盤 灯台 渡り鳥 忘れ傘 落葉 若葉 青嵐 野分 秋桜 山茶花 椿 桔梗 藤波 竜胆 紫陽花 向日葵 沈丁花 金木犀 白樺 柳 楓 松風 竹林 梅が香 桜坂 花筏 花吹雪 葉隠 苔庭')
J_FOLK = sp('権兵衛 喜八 与作 三太郎 源太 寅次 勘太 銀次 政吉 辰五郎 熊吉 弥七 新八 平助 留吉 半蔵 小鉄 大将 女将 若旦那 親方 源さん 八っつぁん ふくちゃん おたま おりん おこま おせん お千代 おきく')
J_LUCK = sp('大福 笑福 福助 鶴亀 七福 八福 百福 千福 一番星 二番星 一等賞 満月 三日月 丸八 角一 丸十 大当り 万歳 太平 永楽 宝船 打出の小槌 達磨 だるま 福笑い 恵比寿屋 布袋屋 千両 万両 七転八起')
J_KANA = sp('ひなた こだま つむぎ ほのか さざなみ うたかた まほろば たそがれ あかつき いろは そよかぜ ともしび よつば つばき ひばり すずめ かもめ とんぼ ほたる しずく こはる あかね あやめ なごみ くつろぎ よりみち まわりみち ひとやすみ おひさま おつきさま あさがお ゆうがお ふうせん しゃぼん玉 かくれんぼ ぶらんこ てまり こけし')
J_KATA = sp('ルナ コメット オリオン ポラリス ネビュラ カシオペア アンドロメダ サターン ミラージュ エトワール シャンデリア カナリア フラミンゴ マーメイド スワン ペガサス ユニコーン パピヨン ローズ アイリス ジャスミン ミモザ アマリリス サファイア ルビー エメラルド オパール トパーズ クリスタル プリズム カレイド レインボー サンセット ミッドナイト トワイライト ムーンライト スターダスト シグナル ノスタルジア メランコリー セレナーデ ワルツ ボレロ タンゴ カプリス メルヘン ファンタジア ロマンス シルエット エコー リズム メロディ アンティーク レトロ モダン モノクロ タイムマシン ロケット プラネット グラビティ メトロ カプセル ネオン パラダイス')
J_SUR = sp('大久保 中村 小林 渡辺 佐藤 高橋 田中 伊藤 加藤 吉田 山口 井上 木村 林田 清水 斎藤 池田 橋本 石川 前田 藤田 岡田 後藤 長谷川 村上 近藤 石井 坂本 遠藤 青木 西村 福田 太田 三浦 岡本 中島 原田 小野 竹内 金子 和田 中山 石田 上田 森田 柴田 酒井 工藤 横山 宮崎 宮本 内田 高木 安藤 谷口 大野 丸山 今井 河野 藤原 村田 武田 上野 杉山 増田 菅原 平野 大塚 千葉 久保 松井 岩崎 桜井 野口 木下 松尾 菊地 野村 佐野 渡部 古川 新井 小川 浜田 市川 水野 小松 島田 山内 飯田 西田 東山 南雲 北条 黒川 白石 赤坂 緑川 早乙女 神楽 九条 五十嵐 雨宮 月島 星野 夏目 冬木 春日')
J_TOWN = sp('光町 港町 花町 灯町 北口 南口 裏通り 横丁 高架下 三丁目 運河 埠頭 坂下 橋詰 鐘楼 朝日町 夕日町 汐見 霞台 月見台')
# ------------------------------------------------------------------ Chinese (traditional, harbour-city style)
C_PAIR = [a+b for a in sp('金 銀 福 龍 鳳 華 瑞 永 萬 祥 鴻 錦 寶 天 玉 明 新 東 廣') for b in sp('源 興 盛 昌 隆 泰 和 豐 來 滿 城 發') if a != b and a+b not in ('華興', '金城', '東興', '永隆', '永豐', '新和', '廣發', '東城', '華盛', '福昌', '華泰', '東方', '華潤', '天和', '永和', '永豐', '新光')]
C_SUR = [s+'記' for s in sp('陳 李 黃 林 張 吳 劉 蔡 楊 許 鄭 謝 郭 洪 曾 周 葉 蘇 莊 呂 江 何 羅 高 蕭 潘 簡 朱 鍾 彭 詹 胡 施 沈 余 趙 盧 梁 顏 柯 翁 魏 孫 戴 方 宋 鄧 杜 侯 曹 薛 丁 馬 董 唐 藍 石 蔣 古 紀 姚 倪 馮 陸 湯 溫 康')]
C_POEM = sp('明月樓 聽雨軒 醉仙居 望海樓 映月閣 翠竹園 荷香居 紅棉館 白鷺軒 桂花巷 百味齋 如意坊 吉祥閣 四海樓 聚賢莊 同心居 半島軒 清風館 碧波亭 錦鯉閣 梅花庄 紫藤廬 龍門客棧 蓮香閣 松鶴樓 夜來香 大牌檔 老地方 好朋友 十三巷 渡船頭')
C_HALL = [a+b for a in sp('明月 聽雨 醉仙 望海 映月 翠竹 荷香 白鷺 桂花 松鶴 雲來 清風 碧波 錦鯉 紫藤 蓮香 觀潮 聽濤 摘星 攬月 夜雨 晚晴 春暉 秋水') for b in sp('樓 軒 居 閣 館 坊 苑') if a+b not in C_POEM]
# ------------------------------------------------------------------ Korean
K_MIX = [f'{a} {b}' for a in sp('푸른 붉은 하얀 검은 작은 오래된 조용한 행복한 졸린 춤추는 따뜻한 느린 숨은 반짝이는 게으른 노란 초록 수줍은 배고픈 용감한') for b in sp('고래 고양이 달 별 나무 골목 바다 우산 다락방 정원 부엌 토끼 여우 곰 등대 섬 거북이 오리 부엉이 구름 기차 다리 돌고래 연못')]
K_WORD = sp('별빛 달빛 은하수 무지개 노을 새벽 첫눈 소나기 바람개비 나루터 돌담길 장독대 할매집 이모네 삼촌네 형제네 큰누나네 외갓집 욕심쟁이 도깨비 호랑이 까치 제비 두루미 해바라기 진달래 개나리 민들레 코스모스 동백 솔향기 참새 다람쥐 북극성 샛별 초승달 보름달 한마음 청춘 낭만 추억 황금 백두 한라 동해 남산골 북촌')
# ------------------------------------------------------------------ English / neo-latin
E_ADJ = sp('Velvet Paper Copper Hollow Midnight Electric Crooked Silent Golden Broken Lucky Drowsy Scarlet Indigo Glass Salted Wandering Second Last Hidden Lunar Honest Rusty Tender Blind Crimson Quiet Neon Static Polite Amber Borrowed Distant Gentle Ivory Jade Lazy Marble Northern Patient Restless Smoky Tidal Unlikely Violet Winter')
E_NOUN = sp('Heron Lantern Anchor Fox Moth Compass Umbrella Sparrow Whale Tiger Ladder Piano Orchid Parlour Swan Engine Mirror Kettle Harbor Signal Crane Rabbit Theatre Needle Comet Lotus Koi Magpie Antenna Pilot Badger Bridge Candle Cricket Drummer Feather Garden Hammock Island Jacket Kite Lagoon Marigold Notebook Otter Pocket Quarter Raven Sailor Teapot')
E_ONE = sp('NOCTURNE HALCYON VESPER LUMEN ORBITA MERIDIAN KINETIC SOLARIS PARALLAX NIMBUS AURELIA OBLIVION VERTIGO ZENITH CASCADE PHOSPHOR TANGENT VANTA HELIX CIPHER MOSAIC OCTAVE ECLIPSE PRISMA QUARTZ RADIAL SAFFRON TEMPO UMBRA VOLTA WAVEFORM ZEPHYR ARCADIA BALLAST CINDER DYNAMO EMBER FATHOM GOSSAMER HORIZON ISOTOPE JUNIPER KEROSENE LANTERNA MAGNETA NEBULA OBSIDIAN PELAGIC QUIVER RHIZOME SONAR TESSERA UNDERTOW VIOLETTA WHISPER XENON YONDER ZODIAC AFTERGLOW BACKLIGHT CATHODE DAYBREAK EVENTIDE FIRMAMENT GLASSINE HEADLIGHT INTERLUDE JETLAG KALEIDO LOWTIDE MOONCAKE NIGHTJAR OFFSHORE PAPERMOON QUICKSILVER RAINCHECK SKYLARK TIDELINE ULTRAMARINE VANISHING WAYFARER')
T_NAME = sp('ครัวคุณยาย ครัวแม่บัว แสงดาว จันทร์เจ้า บ้านสวน ริมคลอง เรือนไม้ ช้างน้อย มังกรทอง นกฮูก ดอกบัว ตะวันแดง สายฝน ลมทะเล ปลาทอง เสือดำ มะลิ ฟ้าใส ใบเตย รุ่งเรือง โชคดี สุขใจ ทองคำ เพชรงาม พระจันทร์ ดาวเหนือ หิ่งห้อย ผีเสื้อ กระต่าย หนุมาน')
T_BIG = [a+b for a in sp('ครัว บ้าน สวน ลาน ร้าน') for b in sp('แสงดาว ช้างน้อย มังกรทอง นกฮูก ดอกบัว สายฝน ปลาทอง เสือดำ มะลิ ใบเตย รุ่งเรือง โชคดี สุขใจ เพชรงาม ดาวเหนือ หิ่งห้อย ผีเสื้อ กระต่าย')]
# ------------------------------------------------------------------ trades: icon names, room pool, patterns {} = name
TR = {}
def trade(k, icons, rooms, jp=(), cn=(), kr=(), en=(), th=(), pools='APNFLK', look='any'): TR[k] = dict(icons=sp(icons), rooms=rooms, jp=jp, cn=cn, kr=kr, en=en, th=th, pools=pools, look=look)
trade('izakaya', 'sake lantern skewer fish', [8, 11, 16], ('居酒屋 {}', '{}酒場', '酒処 {}', '大衆酒場 {}', '小料理 {}', '炭火焼 {}', '立呑み {}', '酒肴 {}', '海鮮酒場 {}'), ('{}小酒館', '{}熱炒'), ('{} 포차', '{} 주막', '{} 술집'), ('{} Izakaya', '{} Tavern'), ('ร้านเหล้า {}',), 'APFLN', 'warm')
trade('ramen', 'bowl chop steam pig', [8, 16], ('麺屋 {}', 'らーめん {}', '中華そば {}', '{}軒', 'つけ麺 {}', '豚骨 {}', '味噌らーめん {}', '夜鳴きそば {}'), ('{}牛肉麵', '{}雲吞麵', '{}拉麵'), ('{} 라면', '{} 칼국수', '{} 냉면'), ('{} Noodle Bar', '{} Ramen'), ('ก๋วยเตี๋ยว {}',), 'APFLJ', 'warm')
trade('sushi', 'fish wave shrimp crab', [8, 18], ('鮨 {}', '寿司処 {}', '立喰い寿司 {}', '海鮮丼 {}', '魚河岸 {}'), ('{}海鮮酒家', '{}魚蛋'), ('{} 횟집', '{} 초밥'), ('{} Oyster Bar', '{} Fish Market'), ('ซีฟู้ด {}',), 'APLF', 'cool')
trade('grill', 'flame skewer cow hen', [8, 16], ('焼肉 {}', '焼鳥 {}', 'ホルモン {}', '串カツ {}', '鉄板焼 {}', 'お好み焼き {}', 'たこ焼き {}', '牛たん {}'), ('{}燒臘', '{}鍋貼', '{}烤鴨'), ('{} 갈비', '{} 치킨', '{} 삼겹살', '{} 곱창'), ('{} Grill', '{} Yakitori'), ('หมูกระทะ {}',), 'AFLP', 'hot')
trade('curry', 'bowl leaf flame', [8, 16], ('カレー {}', '洋食 {}', '定食 {}', 'とんかつ {}', '天ぷら {}', 'そば処 {}', '手打うどん {}', 'おでん {}', '食堂 {}', '弁当 {}'), ('{}小館', '{}餃子館', '{}火鍋', '{}茶餐廳', '{}粥麵'), ('{} 분식', '{} 김밥', '{} 국밥', '{} 만두'), ('{} Canteen', '{} Diner', '{} Kitchen'), ('ข้าวแกง {}', 'ข้าวมันไก่ {}'), 'FNLPS', 'warm')
trade('sweets', 'cake icecream dango cherry', [19, 9], ('甘味処 {}', '和菓子 {}', 'たい焼き {}', 'だんご {}', '洋菓子 {}', 'パン工房 {}', 'かき氷 {}'), ('{}餅家', '{}糖水', '{}豆花', '{}珍珠奶茶'), ('{} 떡집', '{} 빵집', '{} 호떡'), ('{} Bakery', '{} Gelato', '{} Donuts'), ('ขนมหวาน {}',), 'KANL', 'pastel')
trade('kissa', 'cup steam rose cat', [11, 14, 16], ('喫茶 {}', '純喫茶 {}', '珈琲 {}', '名曲喫茶 {}', '{}珈琲店', '猫カフェ {}'), ('{}咖啡', '{}茶室', '{}冰室'), ('{} 다방', '{} 커피', '{} 찻집'), ('{} Coffee', 'Café {}', '{} Tea Room'), ('กาแฟ {}',), 'TNKP', 'brown')
trade('bar', 'glass moon star bottle', [11], ('BAR {}', 'スナック {}', 'クラブ {}', 'ラウンジ {}', '酒BAR {}', 'パブ {}'), ('{}酒吧',), ('{} 호프', '{} 칵테일'), ('{} Bar', 'Club {}', 'The {}', '{} Lounge', '{} Jazz'), ('บาร์ {}',), 'TPA', 'night')
trade('karaoke', 'mic note star', [10, 15], ('カラオケ {}', '歌声酒場 {}', 'ライブハウス {}'), ('{}卡拉OK', '{}歌廳'), ('{} 노래방', '{} 코인노래방'), ('{} Karaoke', 'Stage {}'), ('คาราโอเกะ {}',), 'TPL', 'candy')
trade('arcade', 'pad ghost die coin', [10, 15, 17], ('ゲームセンター {}', '遊技場 {}', 'パチンコ {}', 'スロット {}', '雀荘 {}', '卓球 {}', 'ダーツ {}'), ('{}遊戲城', '{}麻將館', '{}桌球'), ('{} 오락실', '{} 당구장', '{} 만화방', '{} PC방'), ('{} Arcade', '{} Billiards', '{} Pinball'), (), 'TL', 'candy')
trade('hotel', 'moon key bed star', [2, 4], ('ホテル {}', '旅館 {}', 'カプセル {}', '民宿 {}', '{}荘'), ('{}賓館', '{}大酒店'), ('{} 모텔', '{} 여관', '{} 호텔'), ('Hotel {}', '{} Inn', '{} Capsules'), ('โรงแรม {}',), 'TPN', 'night')
trade('sento', 'bath drop wave', [13, 4], ('{}湯', 'サウナ {}', '銭湯 {}', '岩盤浴 {}'), ('{}浴室', '{}足浴'), ('{} 사우나', '{} 찜질방', '{} 목욕탕'), ('{} Baths', '{} Sauna'), ('นวดไทย {}',), 'PLKJ', 'cool')
trade('pharmacy', 'cross leaf pill', [9, 20], ('{}薬局', '漢方 {}', 'くすりの{}', '薬 {}堂', '鍼灸 {}'), ('{}藥房', '{}中醫', '{}蔘茸'), ('{} 약국', '{} 한의원', '{} 한약방'), ('{} Pharmacy', '{} Apothecary'), ('ร้านยา {}',), 'SKLJ', 'clinic')
trade('clinic', 'tooth cross eye', [20, 5], ('{}歯科', '{}内科', '{}医院', '{}眼科', '{}整骨院', '{}動物病院', '{}皮膚科', '接骨 {}'), ('{}牙科', '{}診所'), ('{} 치과', '{} 의원', '{} 안과'), ('{} Dental', '{} Eye Clinic'), ('ทันตกรรม {}',), 'S', 'clinic')
trade('barber', 'scissors comb pole', [20, 12], ('理容 {}', '美容室 {}', '床屋 {}', 'ヘアサロン {}', '散髪 {}', 'ネイル {}'), ('{}髮廊', '{}理髮'), ('{} 이발소', '{} 미용실'), ('{} Barber', '{} Hair', '{} Tattoo'), ('ร้านตัดผม {}',), 'SKTF', 'pastel')
trade('laundry', 'drop bubble shirt', [13], ('コインランドリー {}', 'クリーニング {}', '洗濯 {}'), ('{}洗衣', '{}乾洗'), ('{} 세탁소', '{} 빨래방'), ('{} Laundromat', '{} Dry Clean'), ('ซักรีด {}',), 'KS', 'cool')
trade('books', 'book eye owl', [14, 17], ('古書 {}', '{}書店', '古本 {}', 'まんが {}', '貸本 {}', '文具 {}', '画材 {}'), ('{}書局', '{}文具'), ('{} 서점', '{} 문구', '{} 책방'), ('{} Books', '{} Comics', '{} Stationery'), ('หนังสือ {}',), 'SNPA', 'brown')
trade('records', 'record note guitar', [14, 21], ('レコード {}', '楽器 {}', '中古CD {}', '音盤 {}'), ('{}唱片', '{}琴行'), ('{} 레코드', '{} 악기'), ('{} Records', '{} Guitars', '{} Synths'), ('แผ่นเสียง {}',), 'TPS', 'night')
trade('electro', 'bolt chip radio bulb', [21, 6], ('{}電機', '電子部品 {}', '無線 {}', '{}カメラ', '時計修理 {}', 'パーツの{}', '家電 {}', '中古PC {}'), ('{}電器', '{}電腦', '{}手機'), ('{} 전자', '{} 컴퓨터', '{} 카메라'), ('{} Electric', '{} Camera', '{} Robotics', '{} Radio'), ('ซ่อมมือถือ {}',), 'STLA', 'cool')
trade('clothes', 'shirt hanger glasses shoe', [12], ('古着 {}', '呉服 {}', '紳士服 {}', '{}靴店', '帽子 {}', '眼鏡 {}', '洋装 {}', '鞄 {}', '仕立 {}'), ('{}時裝', '{}西服', '{}鞋店', '{}眼鏡'), ('{} 양복점', '{} 구두', '{} 안경', '{} 한복'), ('{} Vintage', '{} Tailor', '{} Optics', '{} Shoes', '{} Denim'), ('ตัดสูท {}',), 'STPN', 'any')
trade('market', 'cart apple fishbone clock24', [9], ('{}商店', '{}青果', '{}精肉店', '{}鮮魚店', '{}米店', '{}酒店', '{}豆腐店', '深夜市場 {}', '{}マート', '乾物 {}', '{}茶舗'), ('{}士多', '{}雜貨', '{}茶莊', '{}水果', '{}海味', '{}米行'), ('{} 상회', '{} 슈퍼', '{} 정육점', '{} 과일', '{} 반찬'), ('{} Market', '{} Grocer', '{} 24'), ('ของชำ {}', 'ตลาด {}'), 'SLFA', 'fresh')
trade('flower', 'rose leaf tulip', [22, 9], ('花 {}', '生花 {}', '花屋 {}', '盆栽 {}', '金魚 {}', '小鳥 {}'), ('{}花店', '{}水族', '{}雀鳥'), ('{} 꽃집', '{} 수족관'), ('{} Flowers', '{} Aquarium', '{} Bonsai'), ('ดอกไม้ {}',), 'NPKS', 'pastel')
trade('pawn', 'coin yen ring', [21, 12], ('質 {}', '金券 {}', '宝石 {}', '骨董 {}', '買取 {}', '両替 {}', '印章 {}'), ('{}押', '{}金行', '{}珠寶', '{}古玩'), ('{} 전당포', '{} 금은방'), ('{} Pawn', '{} Jewellery', '{} Exchange'), ('ร้านทอง {}',), 'LSA', 'gold')
trade('office', 'pen globe scale key', [0, 5], ('{}法律事務所', '{}不動産', '{}会計', '{}探偵社', '英会話 {}', '{}学習塾', '{}印刷', '{}旅行社', '{}写真館', 'そろばん {}', '{}道場'), ('{}地產', '{}律師', '{}旅行社', '{}補習班', '{}影樓', '{}武館'), ('{} 부동산', '{} 학원', '{} 사진관', '{} 태권도', '{} 여행사'), ('{} Realty', '{} Language School', '{} Detective', '{} Travel', '{} Studio'), ('เรียนภาษา {}',), 'S', 'clinic')
trade('fortune', 'eye hand moon crystal', [4, 11], ('占い {}', '手相 {}', '開運 {}', 'タロット {}', '姓名判断 {}'), ('{}命相', '{}風水'), ('{} 사주', '{} 타로'), ('{} Tarot', 'Madame {}'), ('ดูดวง {}',), 'PTAN', 'night')
trade('garage', 'wrench gear tyre piston', [23, 6], ('{}モータース', 'タイヤ {}', '{}自動車', 'チューニング {}', '{}鉄工所', '板金 {}', '自転車 {}', '{}工務店', '釣具 {}', '{}硝子店'), ('{}車房', '{}五金', '{}單車'), ('{} 정비소', '{} 철물점', '{} 자전거'), ('{} Garage', '{} Speed Shop', '{} Tyres', '{} Cycles', '{} Tools'), ('อู่ {}',), 'SALT', 'steel')
trade('cinema', 'film mask star', [10, 5], ('映画館 {}', '名画座 {}', '演芸場 {}', '劇場 {}', '寄席 {}', '人形劇 {}', '画廊 {}'), ('{}戲院', '{}畫廊'), ('{} 극장', '{} 소극장', '{} 화랑'), ('{} Cinema', '{} Theatre', '{} Gallery'), (), 'PTN', 'gold')
trade('port', 'anchor crane fish wave', [6, 9, 23], ('{}海運', '{}水産', '{}倉庫', '{}製氷', '{}船具', '{}冷蔵', '{}港運', '{}造船', '{}缶詰', '船食 {}'), ('{}船務', '{}冷凍', '{}貨倉'), ('{} 해운', '{} 수산', '{} 창고'), ('{} Shipping', '{} Cold Store', '{} Marine Supply', '{} Lines', '{} Ice Works'), (), 'SPA', 'steel')
POOL = dict(A=J_ANIMAL, N=J_NO, P=J_POEM, F=J_FOLK, L=J_LUCK, K=J_KANA, T=J_KATA, S=J_SUR, J=[p[0]+q for p in sp('松 竹 梅 桜 菊 藤 桐 萩') for q in sp('乃 屋 庵 亭 園 泉')])
MIX = dict(  # trades and languages per district
 core=(dict(karaoke=5, arcade=6, bar=6, clothes=4, electro=4, cinema=3, ramen=4, izakaya=3, records=3, kissa=2, hotel=3, fortune=2, market=2, barber=2, pawn=2, grill=2, sushi=1), dict(jp=62, en=20, kr=9, cn=9)),
 market=(dict(izakaya=8, ramen=6, grill=7, sushi=5, curry=6, sweets=5, market=7, kissa=2, flower=2, pharmacy=2, pawn=2, clothes=2, sento=1, bar=2), dict(jp=70, cn=22, en=3, kr=5)),
 harbour=(dict(port=12, garage=5, sushi=3, market=3, izakaya=2, kissa=1, bar=2, office=1), dict(jp=60, en=25, cn=10, kr=5)),
 biz=(dict(office=5, clinic=6, clothes=5, kissa=5, pharmacy=3, bar=3, hotel=3, market=2, barber=2, sushi=2, curry=2, electro=2, records=1, flower=2, cinema=1), dict(jp=58, en=32, kr=6, cn=4)),
 danchi=(dict(laundry=4, curry=5, clinic=4, market=7, pharmacy=3, kissa=4, barber=4, ramen=4, izakaya=4, books=3, garage=2, sento=3, sweets=3, electro=2, office=3, flower=2, pawn=1), dict(jp=82, cn=8, kr=7, en=3)),
 soi=(dict(grill=6, curry=6, karaoke=4, bar=5, ramen=3, sento=3, fortune=3, barber=3, hotel=3, market=4, pharmacy=2, sweets=3, arcade=2, clothes=2, electro=2, laundry=1), dict(kr=42, th=20, jp=17, cn=12, en=9)))
USED, IDX = set(), {}
def deal(k, pool):
    """cycle through a shuffled pool, so a stem comes back only after every other one has been used"""
    if k not in IDX: q = pool[:]; R.shuffle(q); IDX[k] = [0, q]
    s = IDX[k]; s[0] += 1; return s[1][(s[0]-1) % len(s[1])]
EN_ALL = [f'{a} {b}' for a in E_ADJ for b in E_NOUN]
def name(lang, tr, big=False):
    if big: return dict(jp=lambda: deal('jpN', POOL['N']) if R.random() < .7 else deal('jpA', POOL['A']), cn=lambda: deal('ch', C_HALL) if R.random() < .5 else deal('cp', C_PAIR), kr=lambda: deal('km', K_MIX), th=lambda: deal('tb', T_BIG), en=lambda: deal('e2', EN_ALL))[lang]()
    if lang == 'jp': c = R.choices(tr['pools'], [len(POOL[q])**.6 for q in tr['pools']])[0]; return deal('jp'+c, POOL[c])
    if lang == 'cn': r = R.random(); return deal('cs', C_SUR) if r < .42 else deal('cp', C_PAIR) if r < .85 else deal('cq', C_POEM)
    if lang == 'kr': return deal('kw', K_WORD) if R.random() < .45 else deal('km', K_MIX)
    if lang == 'th': return deal('t', T_NAME)
    return deal('e1', E_ONE) if R.random() < .4 else deal('e2', EN_ALL)
NAMES = set()
def shop(dist, lang=None, tr=None, short=False):
    """-> dict(trade, lang, name, text, pre, post): text is unique on the map; pre/post is the trade wording around the name"""
    T, L_ = MIX[dist]
    for _ in range(900):
        t = tr or R.choices(list(T), T.values())[0]; g = lang or R.choices(list(L_), L_.values())[0]; P = TR[t][g]
        if not P: g = 'jp'; P = TR[t]['jp']
        p = R.choice(P); n = name(g, TR[t], _ > 25)
        if g == 'cn' and len(n) == 3 and p.startswith('{}') : p = '{}'
        if g == 'en' and p.startswith('The') and n.isupper(): continue
        a, b = p.split('{}'); s = p.format(n)
        if g == 'jp' and (n+b).endswith(('屋屋', '店店', '屋軒', '庵軒', '亭軒', '園軒', '堂堂', '湯湯')) or (short and len(s) > 7): continue
        if s in USED or (n in NAMES and _ < 400): continue
        USED.add(s); NAMES.add(n); return dict(trade=t, lang=g, name=n, text=s, pre=a.strip(), post=b.strip(), icons=TR[t]['icons'], rooms=TR[t]['rooms'], look=TR[t]['look'])
    raise RuntimeError('names exhausted '+dist)
# small secondary lines: never the headline of a sign
POSTER = [f'{a}{b}' for a in sp('夜祭 電波 古書 海月 花火 金魚 灯籠 映画 写真 落語 人形 音楽 陶器 星空 昆虫 鉄道 茶会 将棋 相撲 踊り 怪談 時計 切手 模型 書道') for b in sp('展 市 祭 会 大会 教室 週間 の夜 博 物語')]
P_WHEN = [f'{m}月{d}日' for m in range(1, 13) for d in (3, 7, 12, 18, 21, 24, 28)]
P_MISC = sp('迷い猫 求む助手 空室あり 貸店舗 アルバイト募集 落とし物 火の用心 猫に注意 頭上注意 貼紙禁止 ピアノ教えます 部屋貸します 英語話せます 不用品回収 鍵の救急車 足元注意 静かに 節電中 防犯カメラ作動中 町内清掃 献血受付中 防災訓練 迷子の犬 自転車放置禁止 夜間騒音禁止 回覧板')
BIG = [('緊急歌謡祭', '一夜限り'), ('夜をひらく', '光の炭酸'), ('海の底まで', '潜水列車'), ('眠らない電器', '二十四時間'), ('月へ直行便', '来春就航'), ('雨の日割引', '傘をさして'), ('全自動の恋', '近日公開'), ('静かな革命', '電動二輪')]
FOOD, NIGHT = {'izakaya', 'ramen', 'sushi', 'grill', 'curry', 'sweets', 'kissa'}, {'bar', 'karaoke', 'arcade', 'hotel', 'cinema', 'fortune'}
KN = '〇一二三四五六七八九'
def kan(n): return KN[n] if n < 10 else ('' if n < 20 else KN[n//10])+'十'+(KN[n % 10] if n % 10 else '')
DISH = dict(izakaya='もつ煮 焼鳥 地酒 刺身 おでん 枝豆 角煮', ramen='餃子 炒飯 味噌 塩 替玉 煮卵 豚骨', sushi='穴子 まぐろ 雲丹 かに 鯛 いくら 帆立', grill='牛たん ホルモン つくね 手羽先 上カルビ ハラミ', curry='かつ丼 天丼 唐揚げ 親子丼 日替り定食 コロッケ', sweets='あんみつ 大福 プリン どら焼き いちご大福 抹茶', kissa='ナポリタン 自家焙煎 厚切りトースト プリン クリームソーダ')
WORKS = dict(electro='修理 買取 中古 部品 配線', clothes='仕立直し 古着買取 裾上げ 新作入荷', records='中古盤 買取 試聴できます 輸入盤', books='古書買取 絶版本 漫画全巻 初版本', pawn='高価買取 質預り 時計 貴金属', garage='車検 板金塗装 タイヤ交換 整備', pharmacy='処方せん 漢方相談 胃腸薬 目薬', clinic='予約制 土曜診療 往診可 初診歓迎', barber='顔剃り 白髪染 予約不要 早朝営業', laundry='毛布洗えます 二十四時間 即日仕上げ 靴も洗えます', sento='サウナ 露天風呂 薬湯 手ぶらで入浴', flower='花束 鉢植え 配達承ります 供花', market='産地直送 朝採れ 量り売り 特売日', port='船具 倉庫貸します 荷役 冷蔵', office='空室あり 即入居可 相談無料 受付二階')
SEEN = set()
def sub(lang, tr):
    """small secondary line, true to the trade, never the same twice"""
    f, n = tr in FOOD, tr in NIGHT; c = R.choice; d = R.randint
    for _ in range(300):
        if lang == 'jp':
            k = c('day hour fl walk tel yrs trade trade trade era pct seat last member'.split()); x = c(sp(DISH.get(tr) or WORKS.get(tr) or '年中無休 朝まで営業 初回無料 会員募集 個室完備 お一人様歓迎 飲み放題 学割あり'))
            s = dict(day=lambda: c('月火水木金土日')+'曜定休', hour=lambda: f"{c(['夜', '午後'])}{kan(d(5, 11))}時から{c(['', '朝'+kan(d(1, 6))+'時'])}", fl=lambda: f"{c(['地下'+kan(d(1, 3)), kan(d(2, 9))])}階{c(['', 'へどうぞ', '入口', '奥', '右側', '左側'])}", walk=lambda: f"{c('東西南北')}口{c(['徒歩', '歩いて'])}{kan(d(1, 9))}分", tel=lambda: f'電話 {d(200, 899)}-{d(1000, 9999)}', yrs=lambda: c(['祝開店', '開店', '創業'])+kan(d(2, 90))+'周年', trade=lambda: x+c(['あります', '専門', '', '自慢', 'の店', '名物'] if f else ['', '承ります'] if x[-2:] in ('修理', '整備', '荷役', '往診') else ['']), era=lambda: (lambda e: f"{e[0]}{kan(d(2, e[1]))}年創業")(c([('昭和', 62), ('昭和', 62), ('大正', 14), ('明治', 44), ('平成', 30)])), pct=lambda: f"{c(['本日', '今夜', '雨の日', '月末', '早朝', '平日'])}{kan(d(1, 6))}割引", seat=lambda: f"{c(['二階席', '個室', '座敷', 'テラス席', '半個室'])}{kan(d(2, 60))}{'席' if 0 else '名様まで'}" if f else c(['受付', '入口', '駐車場'])+c(['二階', '裏手', '地下', '右奥', '左奥', 'こちら', '隣']), last=lambda: f"{c(['受付', '入場', '注文'])}{c(['深夜', '翌'])}{kan(d(1, 5))}時まで", member=lambda: f'会員{kan(d(2, 90))}名' if n else f"{c(['今月', '今週', '新春', '夏', '秋', '冬'])}の{c(['特売', '新作', '感謝祭', '一品'] if f else ['特売', '感謝祭', 'ご案内'])}")[k]()
        elif lang == 'cn': s = c([lambda: f'{c(["二", "三", "四", "地下", "五", "六"])}樓{c(["雅座", "上", "全層", "右轉", "左轉", "後座"])}', lambda: f'營業至{c(["凌晨", "深夜"])}{kan(d(1, 6))}點', lambda: f'電話 {d(2000, 8999)} {d(1000, 9999)}', lambda: f'開業{kan(d(3, 80))}年', lambda: f'逢星期{c("一二三四五六")}休息', lambda: c(['招牌', '秘製', '正宗', '自家']) + (c(['牛腩', '叉燒', '魚蛋', '餃子', '奶茶', '豆花', '滷味', '炒飯']) if f else c(['手工', '服務', '工藝'])), lambda: f'{c(["今日", "雨天", "會員", "週末", "學生"])}{c("六七八九")}折'])()
        elif lang == 'kr': s = c([lambda: f'{c(["지하 ", ""])}{d(1, 6)}층{c(["", " 입구", " 안쪽", " 오른쪽"])}', lambda: f'새벽 {d(1, 6)}시까지', lambda: f'전화 {d(200, 899)}-{d(1000, 9999)}', lambda: f'since {d(1961, 2019)}', lambda: f'{c("월화수목금토일")}요일 휴무', lambda: f'{c(["오늘", "주말", "비 오는 날", "단체", "학생"])} {d(1, 5)}0% 할인', lambda: f'{d(3, 60)}년 전통', lambda: f'{d(1, 9)}번 출구 {d(2, 9)}분'])()
        elif lang == 'th': s = c([lambda: f'ชั้น {d(1, 9)}', lambda: f'เปิดถึงตี {d(1, 5)}', lambda: f'โทร {d(200, 899)}-{d(1000, 9999)}', lambda: f'ลด {d(1, 7)}0%', lambda: f'ตั้งแต่ {d(2499, 2560)}', lambda: f'โต๊ะ {d(2, 60)} ที่' if f else f'ซอย {d(1, 60)}'])()
        else: s = c([lambda: f'est. {d(1921, 2019)}', lambda: f'open till {d(1, 6)}', lambda: f'floor {d(2, 19)}', lambda: f'basement {d(1, 4)}', lambda: f'tel. {d(200, 899)}-{d(1000, 9999)}', lambda: c(['ring', 'knock'])+' '+c(['once', 'twice', 'softly', 'three times', 'hard']), lambda: f'{c(["left", "right"])} at the {c(["stairs", "lift", "fish tank", "blue door", "cat", "phone box", "mirror"])}', lambda: f'closed {c(["Mondays", "Tuesdays", "in August", "when it snows", "Sundays", "on full moons"])}', lambda: f'no {c(["cover", "umbrellas", "photos", "hurry", "neckties", "shouting", "ghosts"])}', lambda: f'since {d(1921, 2019)}', lambda: f'{c(["cash", "tokens", "members", "vinyl", "analogue"])} only', lambda: f'last {c(["order", "entry", "song", "call"])} {d(1, 5)} am'])()
        if s not in SEEN: SEEN.add(s); return s
    return s
if __name__ == '__main__':
    from collections import Counter
    n = Counter(); 
    for d in MIX:
        s = [shop(d) for _ in range(500)]; print(d, len(IDX), ' / '.join(q['text'] for q in s[-26:]))
    print(len(USED), {k: (v[0], len(v[1])) for k, v in IDX.items()})
