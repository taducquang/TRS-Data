export type Lang = 'en' | 'ja' | 'vi';

export interface DataTableColumn<Row = Record<string, unknown>> {
	key: string;
	label: string;
	align?: 'left' | 'right' | 'center';
	sortable?: boolean;
	sortValue?: (row: Row) => string | number | null | undefined;
	headerClass?: string;
	cellClass?: string;
}

export interface LocalizedText {
	en: string;
	ja: string;
	vi: string;
}

export type LocalizedInput = { en?: string; ja?: string; vi?: string } | string | null | undefined;

export interface CharacterItemSlot {
	itemId: number;
	uses: number;
	kills?: number;
	dropFlag?: boolean;
}

export interface CharacterPortraitVariant {
	id: string;
	path: string;
	label: LocalizedText;
	source: string;
}

export interface CharacterBaseStats {
	hp: number;
	str: number;
	mag: number;
	skl: number;
	agi: number;
	luk: number;
	def: number;
	wlv: number;
	mov: number;
}

export interface CharacterAppearance {
	file: string;
	mapId?: string | null;
	chapterTitle?: LocalizedText;
	index: number;
	level: number;
	classId: number;
	aiByte: number;
	items: Array<number | CharacterItemSlot>;
}

export interface CharacterDialogueRef {
	fileId: string;
	file: string;
	title: LocalizedText;
	recordId: number;
	sceneIndex: number;
	preview: LocalizedText | string;
}

export interface PromotionStep {
	targetClassId: number | null;
	targetClassName: LocalizedText;
	method: 'item' | 'story';
	itemId: number | null;
	minLevel: number | null;
	note: LocalizedText;
	mapSpritePath?: string | null;
	mapSpriteMetaPath?: string | null;
}

export interface PromotionSkillEntry {
	classId: number;
	className: LocalizedText;
	skillId: number;
	source: 'class_innate' | 'class_level';
	level: number | null;
}

export interface CharacterPromotion {
	status: 'none' | 'item' | 'story' | 'special';
	steps: PromotionStep[];
	superProofEligible: boolean;
	summary: LocalizedText;
}

export interface CharacterJoinInfo {
	mapId: string | null;
	chapterId: string | null;
	text: LocalizedText;
}

export interface CharacterLoreQuote {
	fileId: string;
	sceneId: number;
	context: LocalizedText;
	text: LocalizedText;
}

export interface CharacterLoreFact {
	title: LocalizedText;
	text: LocalizedText;
	category?: 'fact' | 'interaction';
	dialogueRef?: { fileId: string; sceneId: number } | null;
}

export interface CharacterLore {
	origin: LocalizedText;
	roleSummary: LocalizedText;
	biography: LocalizedText;
	storyArc: LocalizedText;
	endingNote?: LocalizedText | null;
	notableQuotes: CharacterLoreQuote[];
	facts?: CharacterLoreFact[];
}

export interface CharacterGrowths {
	hp: number;
	str: number;
	skl: number;
	agi: number;
	luk: number;
	def: number;
	wlv: number;
	mag: number;
	mov: number;
}

export interface ConditionalSkill {
	skillId: number;
	level: number;
	requiredClassId: number;
}

export interface CharacterWalkthroughInfo {
	baseClassHtml: string;
	joinHtml: string;
	promotionHtml: string;
	notesHtml: string;
}

export type CharacterRosterGroup =
	| 'playable'
	| 'boss'
	| 'npc'
	| 'trial'
	| 'common_enemy'
	| 'named_no_portrait';

export interface Character {
	id: number;
	name: LocalizedText;
	role?: 'playable' | 'boss' | 'npc';
	rosterGroup?: CharacterRosterGroup;
	isPlayable: boolean;
	isPortraitOnlyNpc?: boolean;
	isFemale?: boolean;
	rosterOrder: number | null;
	portraitId: string | null;
	portraitPath?: string | null;
	talkPortraitPath?: string | null;
	portraits?: CharacterPortraitVariant[];
	titles: LocalizedText[];
	defaultClassId: number | null;
	mapSpriteId?: string | null;
	mapSpritePath?: string | null;
	mapSpriteMetaPath?: string | null;
	baseLevel: number | null;
	baseStats?: CharacterBaseStats | null;
	maxHpCap?: number;
	luckCap?: number;
	movCap?: number;
	innateSkillIds?: number[];
	startingWeapons?: CharacterItemSlot[];
	startingItems: Array<number | CharacterItemSlot>;
	appearances: CharacterAppearance[];
	dialogueRefs?: CharacterDialogueRef[];
	promotion?: CharacterPromotion | null;
	promotionSkills?: PromotionSkillEntry[];
	joinInfo?: CharacterJoinInfo | null;
	lore?: CharacterLore | null;
	growths: CharacterGrowths | null;
	conditionalSkills: ConditionalSkill[];
	walkthrough: CharacterWalkthroughInfo | null;
}

export interface ClassCaps {
	mhp: number;
	str: number;
	skl: number;
	agi: number;
	def: number;
	mag: number;
	wlv: number;
}

export interface TrsClass {
	id: number;
	name: LocalizedText;
	mov: number;
	classType: number;
	expBonus: number;
	classBaseHp?: number;
	maxHpCap?: number;
	luckCap?: number;
	movCap?: number;
	classPortraitPath?: string | null;
	mapSpriteId?: string | null;
	mapSpritePath?: string | null;
	altMapSpriteId?: string | null;
	altMapSpritePath?: string | null;
	caps: ClassCaps;
	weaponFlags: boolean[];
	skillIds: number[];
	unitTypeFlags: boolean[];
}

export interface TrsItem {
	id: number;
	isStub: boolean;
	itemGroup?: 'weapon' | 'item';
	name: LocalizedText;
	description: LocalizedText;
	type: number;
	atk: number;
	hit: number;
	crit: number;
	weight: number;
	uses: number;
	minRange: number;
	maxRange: number;
	grade: number;
	wpic: number;
	iconIndex?: number;
	exclusiveCharId: number;
	exclusiveCharIds?: number[];
	usageNote?: LocalizedText;
	effectId: number;
	pricePerUse: number;
	shopPrice: number;
	artworkPath?: string | null;
}

export interface SkillLearnerCharacter {
	charId: number;
	level: number | null;
	requiredClassId: number;
	source?: 'innate' | 'level' | 'promotion' | 'event';
}

export interface SkillLearners {
	characters: SkillLearnerCharacter[];
	classes: number[];
}

export interface TrsSkill {
	id: number;
	key: string;
	name: LocalizedText;
	iconIndex?: number;
	maskHex: string;
	category: string;
	formula: string;
	description: LocalizedText;
	learners: SkillLearners;
}

export interface TrsTerrain {
	id: number;
	name: LocalizedText;
	avoid: number;
	def: number;
	unk: number;
}

export interface ShopMapRef {
	mapId: string | null;
	chapterOrder?: number | null;
	label: LocalizedText;
	kind?: string;
	x?: number | null;
	y?: number | null;
}

export interface ShopEntry {
	id?: number;
	index?: number;
	key?: string;
	sub?: number;
	kind?: string;
	count?: number;
	items: number[];
	maps?: ShopMapRef[];
	[key: string]: unknown;
}

export type TrsShop = ShopEntry;

export interface ShopsData {
	entries: ShopEntry[];
	chapterOrder: unknown[];
	pairs: unknown[];
}

export interface TeamEntry {
	id?: number;
	index?: number;
	teamId?: number;
	gold?: number;
	flags?: number;
	udataFileName?: string;
	[key: string]: unknown;
}

export interface TeamsData {
	recordCount: number;
	teams: TeamEntry[];
}

export interface SupportPair {
	supporterId: number;
	bonus: number;
	type?: string;
	relationType?: string;
}

export interface SupportRecord {
	targetId: number;
	supporters: SupportPair[];
}

export interface SupportEdge {
	targetId: number;
	supporterId: number;
	bonus: number;
	type?: string;
	relationType?: string;
}

export interface SupportAura {
	skillId: number | null;
	key: string;
	itemId?: number;
	range: number;
	hit: number;
	avoid: number;
	crit: number;
	critEva: number;
}

export interface RelationshipsData {
	sourceOffset: string;
	recordCount: number;
	edgeCount: number;
	supportRange: number;
	records: SupportRecord[];
	edges: SupportEdge[];
	auras: SupportAura[];
}

export type RegionPlaceKind =
	| 'capital'
	| 'city'
	| 'town'
	| 'port'
	| 'fort'
	| 'shrine'
	| 'wilds';

export interface RegionViewport {
	x: number;
	y: number;
	w: number;
	h: number;
}

export interface RegionPlace {
	id: string;
	kind: RegionPlaceKind;
	accessible: boolean;
	mapId?: string | null;
	x?: number;
	y?: number;
	name: LocalizedText;
	note: LocalizedText;
	fact?: LocalizedText;
	characterIds?: number[];
}

export interface RegionEntry {
	id: string;
	overlay: string;
	x: number;
	y: number;
	viewport?: RegionViewport;
	chapters: string;
	name: LocalizedText;
	factionId: string;
	summary: LocalizedText;
	facts?: LocalizedText[];
	places?: RegionPlace[];
	characterIds?: number[];
}

export interface FactionEntry {
	id: string;
	color: string;
	leader: string;
	leaderIds?: number[];
	name: LocalizedText;
	summary: LocalizedText;
}

export interface RegionsData {
	regions: RegionEntry[];
	factions: FactionEntry[];
}

export interface ChapterUnitEntry {
	charId: number;
	portraitPath: string | null;
	name: LocalizedText;
	classId: number;
	className: LocalizedText | null;
	level: number;
	isNewRecruit?: boolean;
	recruitLevel?: number | null;
	mapX?: number | null;
	mapY?: number | null;
	skills: Array<{ id: number; name: LocalizedText }>;
	items: Array<{ id: number; name: LocalizedText; uses?: number; drop?: boolean }>;
	drops: Array<{ id: number; name: LocalizedText }>;
	note: string;
	notes?: LocalizedText;
}

export interface WalkthroughChapter {
	id: string;
	kind: 'map' | 'interlude';
	route: string;
	mapNum: number | null;
	mapId: string | null;
	title: LocalizedText | string;
	objective: LocalizedText | string;
	summary?: LocalizedText | string;
	tactics?: LocalizedText;
	prose?: LocalizedText;
	treasures?: unknown[];
	shops?: unknown[];
	badges: string[];
	portraits: string[];
	recruits?: ChapterUnitEntry[];
	bosses?: ChapterUnitEntry[];
	spotDialogues?: Record<string, { fileId: string; sceneIds: number[]; kind?: string }>;
	proseHtml: string;
}

export interface EndingSlide {
	image: string;
	caption: string | LocalizedText;
}

export interface DesertTreasureEntry {
	index: number;
	x: number;
	y: number;
	itemId: number;
	itemName: LocalizedText;
	note: LocalizedText;
}

export interface WalkthroughData {
	overviewHtml: string;
	chapters: WalkthroughChapter[];
	endingSlides: EndingSlide[];
	endingsHtml: string;
	desertTreasures?: DesertTreasureEntry[];
	roster: unknown[];
	worldHtml: string;
	secretsHtml: string;
	auditHtml: string;
}

export interface MapIndexEntry {
	mapId: string;
	chapterOrder?: number | null;
	tilesX: number;
	tilesY: number;
	pixelWidth: number;
	pixelHeight: number;
	spotCount: number;
	turnEventCount: number;
	rosterCount?: number;
	udataFiles: string[];
	dialogueFileId?: string | null;
}

export type MapSummary = MapIndexEntry;

export interface MapRosterSpawn {
	udataFile: string;
	index: number;
	charId: number;
	classId: number;
	level: number;
	aiByte: number;
	items: Array<number | CharacterItemSlot>;
	faction?: 'player' | 'npc' | 'enemy';
	x?: number | null;
	y?: number | null;
	spawnNote?: string | null;
}

export type MapRosterUnit = MapRosterSpawn;

export interface MapInteractiveSpot {
	x: number;
	y: number;
	terrainId?: number;
	spotCode?: number;
	kind?: string;
	eventType?: number;
	itemId?: number;
	eventSceneId?: number;
	shopId?: number | null;
	dialogueFileId?: string | null;
	verifiedSceneId?: number | null;
	verifiedSceneIds?: number[] | null;
	itemName?: LocalizedText | null;
	[key: string]: unknown;
}

export interface MapDetail {
	mapId: string;
	chapterOrder?: number | null;
	image: string;
	pixelWidth: number;
	pixelHeight: number;
	tilesX: number;
	tilesY: number;
	dialogueFileId?: string | null;
	placementGroups: Array<Record<string, unknown>>;
	interactiveSpots: MapInteractiveSpot[];
	objects: Array<Record<string, unknown>>;
	turnEvents: Array<Record<string, unknown>>;
	spotEvents: Array<Record<string, unknown>>;
	terrainGrid: number[];
	scriptRegion: number[];
	udataFiles: string[];
	rosters: MapRosterSpawn[];
}

export interface DialogueIndexEntry {
	id: string;
	file: string;
	category: 'MB1' | 'MG1';
	title?: LocalizedText;
	entryCount: number;
	hasEn: boolean;
	hasVi: boolean;
	preview: LocalizedText | string;
}

export interface DialogueTurn {
	speakerPortraitId: string | null;
	speakerPortraitPath: string | null;
	portraitPath?: string | null;
	speakerCharId: number | null;
	speakerName: LocalizedText | null;
	text: LocalizedText;
}

export interface DialogueEntry {
	index: number;
	recordId: number;
	speakers: number[];
	isMetadata: boolean;
	text: LocalizedText;
	turns?: DialogueTurn[];
}

export interface DialogueFile {
	file: string;
	category: 'MB1' | 'MG1';
	title?: LocalizedText;
	entries: DialogueEntry[];
}

export interface BattleAnimationManifestItem {
	id: string;
	groupId?: string;
	ownerName?: LocalizedText;
	frameCount: number;
	frameWidth: number;
	frameHeight: number;
	cols: number;
	rows: number;
	scriptNames: string[];
	preview: string;
	sheet: string;
	data: string;
}

export interface BattleSpriteGroup {
	id: string;
	category: 'hero' | 'class' | 'monster';
	charId?: number | null;
	classId?: number | null;
	name: LocalizedText;
	portraitPath?: string | null;
	variants: string[];
}

export interface PortraitAnimEntry {
	id: string;
	charId?: number | null;
	characterName: LocalizedText;
	portraitPath: string;
}

export interface UnitSpriteManifestItem {
	id: string;
	animations: string[];
}

export interface BattleBackgroundMeta {
	terrainId: number;
	name: LocalizedText;
	isArena?: boolean;
}

export interface AnimationsManifest {
	battle: BattleAnimationManifestItem[];
	battleGroups?: BattleSpriteGroup[];
	units: UnitSpriteManifestItem[];
	portraits: string[];
	portraitAnims?: PortraitAnimEntry[];
	battleBackgrounds: string[];
	battleBackgroundMeta?: Record<string, BattleBackgroundMeta>;
	skillBackgrounds?: string[];
}

export type AnimationsData = AnimationsManifest;

export interface UnusedPreviewUnit {
	charId?: number | null;
	name: LocalizedText;
	className: LocalizedText;
	level?: number | null;
	portraitPath?: string | null;
	mapSpritePath?: string | null;
	items?: LocalizedText[];
}

export interface UnusedItemStats {
	atk?: number;
	hit?: number;
	crt?: number;
	wt?: number;
	uses?: number;
	range?: string | number;
	price?: number;
	type?: number | string;
	itemGroup?: string;
}

export interface UnusedItem {
	id?: string;
	category?: string;
	title?: string;
	name?: string;
	discPath?: string;
	description?: string;
	localizedName?: LocalizedText;
	localizedDesc?: LocalizedText;
	summary?: LocalizedText;
	isEmptyStub?: boolean;
	itemId?: number;
	iconIndex?: number;
	wpic?: number;
	itemType?: number;
	itemStats?: UnusedItemStats;
	mapId?: string;
	tilesX?: number;
	tilesY?: number;
	rosterCount?: number;
	totalUnits?: number;
	previewUnits?: UnusedPreviewUnit[];
	dialogueFileId?: string | null;
	previewLines?: LocalizedText[];
	sizeBytes?: number;
	width?: number;
	height?: number;
	status?: string;
	hypothesis?: string;
	tags?: string[];
	pixelHash?: string;
	duplicateGroup?: string | null;
	notes?: string;
	meta?: Record<string, unknown>;
	anomaly?: string;
	anomalies?: string[];
	imageRelPath?: string | null;
	[key: string]: unknown;
}

export interface UnusedReportData {
	volumeId?: string;
	bootExecutable?: string;
	exeSha256?: string;
	totalDiscFiles?: number;
	categoryCounts?: Record<string, number>;
	anomalousCounts?: Record<string, number>;
	items: UnusedItem[];
	idGaps?: unknown[];
	directoryFileCounts?: Record<string, number>;
	categories?: unknown[];
	summary?: Record<string, unknown>;
	[key: string]: unknown;
}

export interface MechanicsStat {
	key: string;
	label: LocalizedText;
	cap: LocalizedText;
	summary: LocalizedText;
	details: LocalizedText;
}

export interface MechanicsFormula {
	id: string;
	category: 'offense' | 'accuracy' | 'crit' | 'speed' | 'progression';
	title: LocalizedText;
	equation: LocalizedText;
	explanation: LocalizedText;
	notes?: LocalizedText | null;
}

export interface MechanicsCalculatorParams {
	sklHitMult: number;
	asAvoidMult: number;
	lukAvoidMult: number;
	sklCritDiv: number;
	lukCritEvaMult: number;
	doubleAttackDiff: number;
	critDamageMode: string;
	charismaBonus: number;
	starKillThreshold: number;
	starCritPerKill: number;
	starCritMax: number;
}

export interface MechanicsSkillGroup {
	id: string;
	title: LocalizedText;
	summary: LocalizedText;
	skillIds: number[];
	statEffects: LocalizedText;
}

export interface MechanicsSpecialNote {
	id: string;
	badge: LocalizedText;
	title: LocalizedText;
	summary: LocalizedText;
	details: LocalizedText;
	charIds: number[];
	skillIds: number[];
	itemIds: number[];
}

export interface MechanicsData {
	stats: MechanicsStat[];
	formulas: MechanicsFormula[];
	calculatorParams: MechanicsCalculatorParams;
	skillGroups: MechanicsSkillGroup[];
	specialNotes: MechanicsSpecialNote[];
}

export interface BattleSpriteMapEntry {
	charId: number;
	weaponKey: number;
	gender?: number;
	buId: string;
}

export interface BattlePaletteMapEntry {
	charId: number;
	upalId: number;
}

export interface BattleSpriteMapData {
	classes: Record<string, BattleSpriteMapEntry[]>;
	palettes?: Record<string, BattlePaletteMapEntry[]>;
	extraBattle?: Record<string, BattleAnimationManifestItem>;
}

export interface BattlePalettesData {
	colorCount: number;
	buClutColorCount?: number;
	upals: Record<string, string>;
	buCluts: Record<string, string>;
	wpnpals?: Record<string, string[]>;
	glowWeaponIds?: number[];
}
