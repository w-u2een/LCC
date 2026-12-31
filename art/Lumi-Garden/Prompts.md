# Lumi 的星光花园 · 成员头像提示词

Lumi 保留蓝白四角星与暖白星核。64 位成员以花、叶、果实和种子为灵感，借用她的琉璃材质，各自保留不同的轮廓和光泽。造型是基于昵称的创作设定，不绑定任务角色。

## 使用方式

每次都上传同一张 [Lumi 定稿图](lumi_avatar_blue.png)，用来参考光线与材质。打开 [离线提示词库](Lumi-Garden.html) 可以搜索与复制。

- 先试第 01 组。每段英文提示词独立使用，生成一张含四枚头像的透明方图。推荐 2048 × 2048，沿横竖中线等分，按下表命名为 Nova.png 等。若工具仅支持 1024 方图，每格仍有 512 像素。
- 有些模型可能画出假透明底、交换位置或偏离中心。先按造型对照名字，再检查透明度和边缘。32 像素下检查轮廓，浅色和深色底各看一次。单个成员有问题时，直接用 single 目录下同名提示词重画。
- 如果工具支持一次提交多个独立任务，优先使用 single 的 64 份文本，每个任务附同一张参考图，输出独立 PNG。批量清单 prompts.json 是通用数据，使用前需按目标工具的字段映射。

## 切图对照

|组别|左上|右上|左下|右下|
|---|---|---|---|---|
|01 初见|[Nova · 珊瑚大丽花](single/Nova.txt)|[Clover · 薄荷四叶草](single/Clover.txt)|[Lyra · 雾蓝铃兰](single/Lyra.txt)|[Nox · 夜紫郁金香](single/Nox.txt)|
|02 向阳|[Sol · 蜂蜜向日葵](single/Sol.txt)|[Dawn · 朝霞牵牛花](single/Dawn.txt)|[Elio · 橘金鹤望兰](single/Elio.txt)|[Lux · 柠金马蹄莲](single/Lux.txt)|
|03 林间|[Hazel · 榛果双子](single/Hazel.txt)|[Willow · 青柳垂枝](single/Willow.txt)|[Maple · 琥珀枫叶](single/Maple.txt)|[Cedar · 松青雪松](single/Cedar.txt)|
|04 月下|[Selene · 月白昙花](single/Selene.txt)|[Nyx · 靛夜蝴蝶兰](single/Nyx.txt)|[Eira · 雪青雪滴花](single/Eira.txt)|[Seren · 暮粉晚樱](single/Seren.txt)|
|05 水岸|[River · 碧水睡莲](single/River.txt)|[Kai · 海葡萄](single/Kai.txt)|[Finn · 翡翠鳍叶](single/Finn.txt)|[Rhea · 藕粉莲蓬](single/Rhea.txt)|
|06 星轨|[Astra · 矢车蓝紫菀](single/Astra.txt)|[Orion · 赤铜火炬花](single/Orion.txt)|[Vega · 蔷薇织梭](single/Vega.txt)|[Altair · 金茶翅果](single/Altair.txt)|
|07 风过|[Zephyr · 风旋鸡蛋花](single/Zephyr.txt)|[Echo · 回声蕨芽](single/Echo.txt)|[Sky · 云絮棉花](single/Sky.txt)|[Aria · 莓粉香豌豆](single/Aria.txt)|
|08 常青|[Fern · 新绿蕨叶](single/Fern.txt)|[Ivy · 孔雀绿常春藤](single/Ivy.txt)|[Olive · 鼠尾草绿橄榄](single/Olive.txt)|[Aspen · 金绿山杨](single/Aspen.txt)|
|09 盛放|[Iris · 蓝紫鸢尾](single/Iris.txt)|[Flora · 芍药粉牡丹](single/Flora.txt)|[Freya · 酒红玫瑰](single/Freya.txt)|[Althea · 木槿橘粉](single/Althea.txt)|
|10 冬藏|[Noelle · 冬青红果](single/Noelle.txt)|[Rowan · 朱橙花楸](single/Rowan.txt)|[Atlas · 棕金松塔](single/Atlas.txt)|[Sylvie · 森林橡实](single/Sylvie.txt)|
|11 天光|[Aurora · 极光郁金香](single/Aurora.txt)|[Celeste · 晴蓝飞燕草](single/Celeste.txt)|[Aether · 烟紫蒲公英](single/Aether.txt)|[Sirius · 铂金水仙](single/Sirius.txt)|
|12 拾香|[Sage · 灰紫鼠尾草](single/Sage.txt)|[Elise · 杏粉小苍兰](single/Elise.txt)|[Vera · 玉绿芦荟](single/Vera.txt)|[Clara · 梨白栀子](single/Clara.txt)|
|13 小行星|[Elara · 蜜桃海棠](single/Elara.txt)|[Estelle · 香槟蜡梅](single/Estelle.txt)|[Cosmo · 桃红波斯菊](single/Cosmo.txt)|[Aster · 蓝莓翠菊](single/Aster.txt)|
|14 果园|[Eden · 石榴红](single/Eden.txt)|[Felix · 金橘](single/Felix.txt)|[Mira · 胭脂无花果](single/Mira.txt)|[Luca · 青柠切片](single/Luca.txt)|
|15 远行|[Leon · 狮鬃万寿菊](single/Leon.txt)|[Hugo · 可可荚](single/Hugo.txt)|[Theo · 琥珀银杏](single/Theo.txt)|[Rune · 墨绿龟背竹](single/Rune.txt)|
|16 花笺|[Julian · 紫藤](single/Julian.txt)|[Ellis · 孔雀蓝桉叶](single/Ellis.txt)|[Juno · 胭脂红掌](single/Juno.txt)|[Cassian · 肉桂双卷](single/Cassian.txt)|

## 01 初见

左上 Nova（珊瑚大丽花）　右上 Clover（薄荷四叶草）　左下 Lyra（雾蓝铃兰）　右下 Nox（夜紫郁金香）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — A coral dahlia opening in a sudden burst. Eight broad, rolled outer petals cradle a second, staggered whorl of five short apricot curls. Leave a tiny folded rosette at the center. The silhouette is a lively scalloped disc. Color anchors #FF725D and #FFC287.

TOP RIGHT — One lucky clover tilted 18 degrees clockwise. Four plump, heart-shaped jade leaflets meet at their narrow bases, each with a deep notch facing out. A short hooked stem peeks out at lower left. Keep the lobes broad and unmistakably leafy. Color anchors #25AE79 and #ACED97.

BOTTOM LEFT — A tiny lyre-shaped arch of blue-violet glass carries two hanging lily-of-the-valley bells, one slightly higher and smaller. Each has a clearly flared three-scallop hem. A single curved leaf sweeps up the left side to frame the pair. Color anchors #7488DC and #C1D4FF.

BOTTOM RIGHT — A closed black-violet tulip seen from the side. Two deep plum petals wrap tightly across a lighter upright inner petal, making three distinct soft peaks. Give the broad egg-shaped bud a bright lavender lip along the overlaps. No stem. Color anchors #51357C and #B78FDF.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 02 向阳

左上 Sol（蜂蜜向日葵）　右上 Dawn（朝霞牵牛花）　左下 Elio（橘金鹤望兰）　右下 Lux（柠金马蹄莲）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — A face-on sunflower with ten short spoon-shaped golden rays around one broad amber-brown, gently domed seed disc. The disc spans almost half the flower. Use a single smooth surface instead of individual seeds. Color anchors #F8AF24 and #FFDF77.

TOP RIGHT — A morning glory seen slightly into its open trumpet. A single continuous rippling rim forms a broad tilted oval, with five soft folds descending toward a deep peach throat slightly below center. The upper lip catches dawn pink. Color anchors #F0828A and #FFE0A0.

BOTTOM LEFT — A compact bird-of-paradise flower in profile. Three tall swept orange plumes fan upward from one thick, gently upturned ochre boat. One short muted indigo tongue points right. A bold, asymmetric silhouette like a sunrise in flight. Color anchors #F58429 and #FFC855.

BOTTOM RIGHT — One pale lemon calla lily, upright in three-quarter view. A single wide curled sheet wraps into a tapered funnel, with one corner rising high on the left. A thick golden spadix emerges from the lower fold like a little candle. Color anchors #D5A22C and #FFF3B0.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 03 林间

左上 Hazel（榛果双子）　右上 Willow（青柳垂枝）　左下 Maple（琥珀枫叶）　右下 Cedar（松青雪松）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — A pair of round hazelnuts nestled together, one high, one low, each with a distinct pointed tip. Their lower halves sit in a shared scalloped olive husk. Give each toasted amber nut a broad curved reflection. Color anchors #A65A35 and #EAB576.

TOP RIGHT — One short bowed willow twig supports three long blade-shaped leaves cascading together. The middle leaf hangs lowest and the outer leaves turn gently away. Make each blade wide enough to read, with clear air between tips. Color anchors #579E76 and #C0DF87.

BOTTOM LEFT — A single amber-red maple leaf tilted slightly left. One dominant upper lobe, two wide side lobes and two short basal lobes form a crisp five-lobed outline. Use deep notches, smooth margins and a tiny curved petiole. Color anchors #D64B32 and #FFAF43.

BOTTOM RIGHT — A compact cedar sprig seen straight on. Three tiers of broad, flattened evergreen fans step outward toward the base, building a soft triangular canopy. Each fan is fused glass with two rounded scallops. No individual needles or trunk. Color anchors #24786E and #7EC4AA.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 04 月下

左上 Selene（月白昙花）　右上 Nyx（靛夜蝴蝶兰）　左下 Eira（雪青雪滴花）　右下 Seren（暮粉晚樱）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — A moonlit epiphyllum opening sideways. Five milky cupped petals form a low luminous bowl, cradled by three longer lavender sepals that sweep up on the left like a crescent moon. Keep lavender along the outer edges for contrast. Color anchors #8F85C1 and #FFF6D7.

TOP RIGHT — A front-facing midnight moth orchid. Two generous indigo wing petals spread sideways, one rounded petal stands above, and a folded lilac lip curls down between two small lower sepals. The lip is a distinct hollow pocket. Color anchors #49449B and #A888F1.

BOTTOM LEFT — A single snowdrop bowing left from a compact hooked teal stem. Three long milk-glass drops hang from a jade cap, parting just enough to show a tiny mint scallop within. Two outer drops flare away at the bottom. Color anchors #529D9B and #E1F6E4.

BOTTOM RIGHT — One open twilight cherry blossom viewed head-on. Five almost circular shell-pink petals each have a single small V notch on the outside edge. Three short rose-colored beads nestle at the middle. Leave narrow clefts between petals. Color anchors #CB699C and #FFD3DF.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 05 水岸

左上 River（碧水睡莲）　右上 Kai（海葡萄）　左下 Finn（翡翠鳍叶）　右下 Rhea（藕粉莲蓬）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — A low turquoise water lily at water level. Three slender inner petals stand up inside a wide outer boat of five overlapping almond-shaped petals. The two lowest petals stretch out like ripples. No water or lily pad. Color anchors #239DA1 and #A0EDDA.

TOP RIGHT — A curved sprig of sea grapes. Seven translucent sea-green spheres in three offset pairs and one tip bead taper along a stout upturned stalk. Keep the grapes in one loose diagonal cluster with a bubbly outline. Color anchors #168E83 and #80DFC1.

BOTTOM LEFT — One broad, curled aquatic leaf shaped like a flowing tail fin. Two large rounded lobes sweep to the upper right, divided by a deep crescent cut. Three thick pleats fan out from a small folded base at lower left. Color anchors #358E63 and #AADF5D.

BOTTOM RIGHT — One plump lotus seed head in three-quarter view. A broad dusty-rose oval top tapers into a short peach base. Five generous recessed cups hold darker rose seeds, arranged in an irregular ring. No petals. Color anchors #B66374 and #F8BB9C.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 06 星轨

左上 Astra（矢车蓝紫菀）　右上 Orion（赤铜火炬花）　左下 Vega（蔷薇织梭）　右下 Altair（金茶翅果）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — A cornflower-violet aster in full bloom. Twelve slim paddle petals form a single evenly spaced fringe around a small golden button. Give the ends soft rounded tips and let every petal curve slightly clockwise. Color anchors #6954BE and #B4A2FF.

TOP RIGHT — One upright red-hot poker flower. Three offset rows of chunky downward bells wrap tightly around a hidden central axis. A trio of little amber buds crowns the tapered copper-red torch. Color anchors #BB4A32 and #FF9957.

BOTTOM LEFT — A wild rosebud angled toward the upper right. A long spindle-shaped pink petal is crossed by two curling satin-glass folds, like a woven shuttle. Two small deep-rose sepals peel back from the base. Color anchors #C35081 and #FFAEBF.

BOTTOM RIGHT — Two winged maple seeds joined at a plump amber hinge at the bottom center. Broad golden wings lift into a wide asymmetric V like a soaring bird, one wing slightly higher. Show one simple raised ridge per wing. Color anchors #B6792D and #FFCF74.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 07 风过

左上 Zephyr（风旋鸡蛋花）　右上 Echo（回声蕨芽）　左下 Sky（云絮棉花）　右下 Aria（莓粉香豌豆）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — A five-petal frangipani viewed from above. Each broad seafoam petal overlaps the next in a pronounced clockwise swoop like a soft pinwheel. Warm butter-yellow washes into the curled inner edges. Color anchors #34AFA5 and #FFE49C.

TOP RIGHT — A single unfurling fiddlehead fern. A thick continuous jade stem rises from the lower left and coils inward through one and a half turns, preserving an open spiral channel. Two small folded leaflets hug its base. Color anchors #208F73 and #95DB91.

BOTTOM LEFT — A cotton boll shaped like a small cumulus cloud. Three pearl-white puffs, the middle one tallest, nestle in a short three-lobed slate-periwinkle calyx. Shade the lower edges in periwinkle. Smooth glass throughout, no fibres. Color anchors #788DC3 and #EDF3FF.

BOTTOM RIGHT — A sweet pea blossom in profile, like a held musical note. One large upright ruffled pink banner curves over two small folded wings and a dark raspberry keel. Keep a generous scoop of air under the overhanging banner. Color anchors #D86399 and #FFB4D4.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 08 常青

左上 Fern（新绿蕨叶）　右上 Ivy（孔雀绿常春藤）　左下 Olive（鼠尾草绿橄榄）　右下 Aspen（金绿山杨）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — An open fern frond leaning gently right. Four pairs of broad lime-green leaflets step up a curved midrib to one terminal blade. Separate each pair with generous cuts so the silhouette reads like a feather. Color anchors #509335 and #BBE36D.

TOP RIGHT — One glossy ivy leaf hanging point down, with a long central point and two rounded, outward-hooked shoulders. Two shallow green ridges radiate from the top notch. Keep the three-lobed shape compact. Color anchors #167A65 and #69C8A0.

BOTTOM LEFT — A single plump green olive suspended beneath two long silver-sage leaves. The leaves spread in opposite directions with one angled up. Let the olive overlap the base of the lower leaf. Keep the fruit dominant. Color anchors #78843C and #D6D997.

BOTTOM RIGHT — A single golden aspen leaf with a near-circular blade, softly scalloped shoulders and one abrupt short tip pointing upper right. A slim flattened stem curves to the lower left. A single raised vein splits the warm yellow disc. Color anchors #B89C29 and #F3E285.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 09 盛放

左上 Iris（蓝紫鸢尾）　右上 Flora（芍药粉牡丹）　左下 Freya（酒红玫瑰）　右下 Althea（木槿橘粉）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — A bearded iris seen frontally. Three tall violet standards gather upright while two wide curled falls cascade down either side of a third forward-facing fall. A small amber stripe rests on the central fall. Color anchors #5841BE and #9D96FA.

TOP RIGHT — A full peony seen from a high three-quarter view. Five broad shell petals form a deep outer bowl around a loose cluster of three large crumpled pink folds. Give the top a billowing, irregular contour. Color anchors #E05581 and #FFC0BC.

BOTTOM LEFT — An open garnet rose seen straight down into a deep spiral. One continuous rolled ribbon winds inward, surrounded by three flaring outer petals with turned-back rims. The outline is an irregular rounded triangle. Color anchors #AB315D and #FF849B.

BOTTOM RIGHT — A hibiscus turned slightly to the left. Five broad overlapping apricot petals with gently rippled edges surround a deep coral throat. One stout curved coral column with three amber bead tips projects toward the upper right. Color anchors #E26D50 and #FFCA9E.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 10 冬藏

左上 Noelle（冬青红果）　右上 Rowan（朱橙花楸）　左下 Atlas（棕金松塔）　右下 Sylvie（森林橡实）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — Two bright holly berries sit in front of a compact V of two deep fir-green holly leaves. Give each leaf just three bold scalloped spines. The larger ruby berry overlaps its smaller twin. No ribbon. Color anchors #C12E47 and #FF8B74.

TOP RIGHT — A dense hanging bunch of five orange rowan berries laid out as a broad triangle, three across the crown and two underneath. One short olive leaf arcs across the top, attached to a small bent stem. Color anchors #D95324 and #FFAB50.

BOTTOM LEFT — A single chestnut pine cone standing upright, wide at the bottom and narrow at the crown. Three staggered tiers of overlapping amber scales look like small shields. Keep the silhouette distinctly stepped. Color anchors #93532E and #EEB468.

BOTTOM RIGHT — One plump chartreuse acorn leaning to the right. The smooth nut ends in a tiny rounded point. A substantial caramel cap with three shallow scallops sits low over the nut, topped with a curved stem. Color anchors #889647 and #E8D58C.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 11 天光

左上 Aurora（极光郁金香）　右上 Celeste（晴蓝飞燕草）　左下 Aether（烟紫蒲公英）　右下 Sirius（铂金水仙）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — An open tulip seen from just above the rim. Three generous pink outer petals turn dramatically outward, exposing a smaller upright cup. Let a narrow mint-green reflection travel over one rose edge like an aurora. Color anchors #D8589D and #FFA8BD.

TOP RIGHT — A single blue delphinium flower in three-quarter profile. Five broad indigo lobes gather around a small lavender double lip, with a conspicuous gently raised backward spur extending to the right. Color anchors #516BCE and #B2BAFF.

BOTTOM LEFT — A single floating dandelion seed. A half-dome fan made from seven fused, broad lilac glass ribs sits above one short curved stalk and a large suspended violet teardrop seed. Keep the umbrella and seed connected. Color anchors #9580C7 and #E1D9FF.

BOTTOM RIGHT — A daffodil seen nearly face-on. Six broad champagne petals surround a forward-projecting golden trumpet with a clean hollow center. Tilt the trumpet slightly left so its flared rim reads clearly. Color anchors #D29734 and #FFF1BB.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 12 拾香

左上 Sage（灰紫鼠尾草）　右上 Elise（杏粉小苍兰）　左下 Vera（玉绿芦荟）　右下 Clara（梨白栀子）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — One short sage flower spike. Three pairs of chunky lavender hooded florets alternate up the stem, with the upper pair almost touching. Two wide grey-green leaves cradle the lowest pair. Color anchors #7B6DAB and #C4B9DF.

TOP RIGHT — A gently arched freesia spray. One large open apricot trumpet faces left, a smaller half-open one points up, and a round pink bud finishes the arc to the right. Keep all three on a short common stem. Color anchors #F08C7D and #FFDFB0.

BOTTOM LEFT — One aloe rosette in a low frontal view. Five fleshy tapered spears emerge from a common curved base. The central spear stands tall, while the two outer blades bend outward near the base. Smooth edges. Color anchors #3A9D72 and #B8E791.

BOTTOM RIGHT — A white gardenia seen obliquely. Three wide porcelain outer petals fold back beneath a compact pair of upright ivory scrolls. One sage-green oval leaf peeks out behind the right side. Deep sage shadows define the perimeter. Color anchors #789C80 and #FFF8DA.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 13 小行星

左上 Elara（蜜桃海棠）　右上 Estelle（香槟蜡梅）　左下 Cosmo（桃红波斯菊）　右下 Aster（蓝莓翠菊）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — A hanging pair of begonia blossoms on one short fork. A broad asymmetric peach fan opens on the left, and a smaller folded coral heart bud hangs at right. Both lean inward like two moons in orbit. Color anchors #E78374 and #FFD4AF.

TOP RIGHT — A translucent wintersweet blossom in side view. Five rounded buttery petals close halfway into a deep bell, revealing a narrow claret inner cup. Give the lower edge a warm amber pool of color. Color anchors #D49949 and #FFE5A4.

BOTTOM LEFT — A flat cosmos blossom with eight broad paddle petals around a rich burgundy disc. Shape each outer end into a shallow three-toothed fan. Two petals swing slightly apart, exposing a slim wedge of open air. Color anchors #D75389 and #FFA5BF.

BOTTOM RIGHT — A quilled China aster reimagined as a compact amethyst pompon. A sturdy rounded, dusty-teal chalice carries a brush of seven short upright purple petal tufts. The silhouette broadens at the crown like a shaving brush. Color anchors #6750A1 and #B698F6.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 14 果园

左上 Eden（石榴红）　右上 Felix（金橘）　左下 Mira（胭脂无花果）　右下 Luca（青柠切片）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — One ripe pomegranate with a round ruby body and a prominent three-lobed crown. A small crescent opening on the right reveals three large translucent garnet seeds. Keep the fruit intact and stemless. Color anchors #BA354D and #FF8972.

TOP RIGHT — One whole oval kumquat tilted slightly left with two tiny spring-green leaves opening like cheerful ears at the top. Give its bottom a soft dimple. A single clear amber crescent traces one side. Color anchors #EF871B and #FFCF50.

BOTTOM LEFT — A single cut fig shown upright, with a gracefully bent neck over a wide pear-shaped base. A thick plum-colored rim encloses a single inset coral teardrop with three pale seed beads near its heart. Color anchors #99477F and #FFA8A1.

BOTTOM RIGHT — A juicy lime half-wheel tipped diagonally upward. Five chunky chartreuse glass wedges radiate from a pale pith hub within one deep-green curved rind. Keep the straight cut edge clearly visible. Color anchors #77A632 and #D5EB60.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 15 远行

左上 Leon（狮鬃万寿菊）　右上 Hugo（可可荚）　左下 Theo（琥珀银杏）　右下 Rune（墨绿龟背竹）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — A marigold in profile like a lion’s mane. Five large rippled folds of tangerine glass form a rounded crown above three broader golden flounces. A small amber calyx gathers the base. No visible disc. Color anchors #DC701A and #FFCB44.

TOP RIGHT — A single stout cacao pod tilted diagonally. A little neck at one end and a blunt taper at the other frame five broad longitudinal flutes. Burnt sienna gathers in the grooves while copper runs along the ridges. Color anchors #9F4935 and #EE9561.

BOTTOM LEFT — One fan-shaped ginkgo leaf with two sweeping golden lobes and a deep central cleft. Three broad radiating folds lead down to a slender short stem. The top edge forms an airy double arc. Color anchors #D7931F and #FFE277.

BOTTOM RIGHT — One compact heart-shaped monstera leaf with a strong slant. Cut two large smooth slots into one side and one into the other. One oval window pierces the blade. Keep the central bridge thick and continuous. Color anchors #147064 and #55BB9A.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```

## 16 花笺

左上 Julian（紫藤）　右上 Ellis（孔雀蓝桉叶）　左下 Juno（胭脂红掌）　右下 Cassian（肉桂双卷）

```text
Create ONE square transparent PNG sprite sheet with exactly FOUR distinct botanical avatars in a precise invisible 2 × 2 grid. Prefer 2048 × 2048 pixels, or the highest available square resolution. Use the same scale and light in every cell. Center the objects at (25%,25%), (75%,25%), (25%,75%) and (75%,75%) measured from the top left. Each object spans about 80% of its own cell on its longest axis and fits within a circle of diameter 88% of that cell. Leave the middle seams empty. No visible grid or labels.

TOP LEFT — A short cascade of wisteria. Two generous wavy lavender florets at the top overlap a narrower middle pair and one deep-violet drop bud at the bottom. Keep the cluster tapering like an inverted bunch of grapes. Color anchors #8055B9 and #D6AEFF.

TOP RIGHT — A small silver-dollar eucalyptus stem slanting upward to the right. Three broad coin-shaped blue-green leaves alternate along the stem, decreasing in size. Use overlapping discs with crisp darker edges. Color anchors #367F91 and #9DD4CB.

BOTTOM LEFT — One large heart-shaped anthurium spathe in lacquered carmine glass. A deep notch divides its rounded shoulders, and a long lower tip curves left. A bold golden spadix leans diagonally out of the center. Color anchors #B52856 and #FB7896.

BOTTOM RIGHT — Two short cinnamon bark scrolls fused side by side, one slightly longer. Seen obliquely from their open ends, each shows a thick inward C curl. A broad warm copper band of reflection runs down the smooth sienna bark. Color anchors #A84E29 and #EFAF6A.

Use the attached lumi_avatar_blue.png only as a reference for the glass material, soft reflections, volume and lighting. These are new botanical companions for Lumi’s garden. Do not include Lumi, reproduce her four-point silhouette, or transfer her blue-white palette.

Sculpt each botanical form from softly domed translucent opal glass. Keep a milky body, subtle inner refraction, a broad silky upper-left reflection and rich color pooled at the edges. Let the color run from the first swatch in thicker glass to the second in thinner illuminated areas. A natural petal fold, seed or calyx takes the place of a glowing core. Only reflected light, no self-illumination.

Use a straight-on orthographic camera and a compact, readable silhouette with rounded edges. Keep overlaps clear at 32 px. Prioritize the silhouette over exact small counts. Use only the requested parts, joined as one cohesive emblem per design. No fine veins, outlines, freestanding specks, extra foliage, faces, text, initials, stars, decorative sparkles, badges, frames, shadows on the background or checkerboard. True alpha transparency to the edges. Each cell is independent. Do not blend the four subjects, swap their positions or combine their colors.
```
