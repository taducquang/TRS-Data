import type { LocalizedText } from '$lib/types';

export interface UnusedDialogueInfo {
	scope: 'full' | 'partial';
	unusedRecordIds?: number[];
	badge: LocalizedText;
	reason: LocalizedText;
}

export const UNUSED_DIALOGUES: Record<string, UnusedDialogueInfo> = {
	MB1_MB69: {
		scope: 'full',
		badge: {
			en: 'Cut Story Event',
			ja: '没イベント',
			vi: 'Sự kiện bị cắt'
		},
		reason: {
			en: 'Unused/cut recruitment subplot featuring the cut character Flit (フリッツ, portrait EF016) and his bride Carina after Runan’s liberation. Never triggers in normal gameplay; linked to #111 Felip only because they share portrait ID 16.',
			ja: '本編未実装の没キャラ「フリッツ」（顔グラEF016）と花嫁カリーナの加入イベント用テキスト。通常プレイでは発生せず、顔グラID 16が共通のためフィリップ（#111）に紐付いています。',
			vi: 'Phân cảnh chiêu mộ bị cắt của nhân vật Flit (chân dung EF016) và vợ mới cưới Carina sau khi được quân Runan giải cứu. Không kích hoạt trong game gốc; chỉ hiện trên hồ sơ #111 Felip do dùng chung mã chân dung 16.'
		}
	},
	MB1_MB19: {
		scope: 'full',
		badge: {
			en: 'Beta / Placeholder Script',
			ja: 'β版・仮テキスト',
			vi: 'Bản nháp / Beta'
		},
		reason: {
			en: 'Unused early beta draft of Map 35 (Zemsellia / Julius) containing developer placeholder strings (“Zemsellia, House 2/3/4”, “Message when Celene/Julius/Elfroze dies”). Replaced in final release by MB18.MES.',
			ja: '第35章（ゼムセリア）の初期β版スクリプト。「民家2/3/4」「死亡時メッセージ」などの開発用仮文言が残っており、製品版ではMB18.MESに差し替えられています。',
			vi: 'Bản nháp beta sớm của Chương 35 (Zemsellia / Julius) còn giữ nguyên các dòng ghi chú lập trình (“Nhà 2/3/4”, “Thông báo khi Celene/Julius/Elfroze tử trận”). Bản chính thức đã dùng MB18.MES thay thế.'
		}
	},
	MB1_MB300: {
		scope: 'full',
		badge: {
			en: 'Debug Template',
			ja: 'デバッグ用テンプレート',
			vi: 'Mẫu Debug'
		},
		reason: {
			en: 'Internal developer debug placeholders for generic support/partner event triggers (“Specific partner event. See above.”, “An event for opposite sexes”).',
			ja: '開発者向けの汎用支援・個別イベント判定用デバッグテンプレート（「特定の相手イベント」「異性用イベント」など）。',
			vi: 'Các câu mẫu debug nội bộ của nhà phát triển để kiểm tra sự kiện hỗ trợ/cặp đôi (“Sự kiện riêng”, “Sự kiện khác giới”).'
		}
	},
	MB1_MB199: {
		scope: 'full',
		badge: {
			en: 'Unused Stub',
			ja: '未使用スタブ',
			vi: 'Tệp rỗng / Cắt'
		},
		reason: {
			en: 'Unreferenced 1-line stub (“Finish.” / 「終了です」) left over from Arena/event scripting alongside MB200–MB218.',
			ja: '闘技場・イベント番号帯（MB200〜MB218）の直前に残された「終了です」のみの未使用スタブファイルです。',
			vi: 'Tệp thoại 1 dòng (“Kết thúc.”) chưa từng được gọi tới, nằm ngay trước nhóm kịch bản Đấu trường MB200–MB218.'
		}
	},
	MB1_DMESPLJ: {
		scope: 'full',
		badge: {
			en: 'Empty Script',
			ja: '空スクリプト',
			vi: 'Tệp trống'
		},
		reason: {
			en: 'Empty placeholder death-quote bank (0 active entries) sitting alongside DMESPL.MES and DMESPLH.MES on the PS1 disc.',
			ja: 'DMESPL.MES / DMESPLH.MES と並んでディスクに収録されている、有効台詞0件の空スクリプトです。',
			vi: 'Tệp dự phòng lời trăn trối tử trận nhưng hoàn toàn trống (0 câu thoại), nằm cạnh DMESPL.MES và DMESPLH.MES trên đĩa PS1.'
		}
	},
	MB1_KANJI: {
		scope: 'full',
		badge: {
			en: 'Debug Font Table',
			ja: 'フォント検証用',
			vi: 'Bảng kiểm tra Font'
		},
		reason: {
			en: 'Developer glyph and kanji character-encoding test script used to verify PS1 bitmap font rendering.',
			ja: 'PS1のフォント・漢字描画を確認するために使われた開発用の文字テストスクリプトです。',
			vi: 'Tệp kiểm thử bảng mã ký tự và chữ Hán của nhà phát triển nhằm thử nghiệm hiển thị font PS1.'
		}
	},
	MG1_GMARL1: {
		scope: 'full',
		badge: {
			en: 'Unused Menu Stub',
			ja: '未使用メニュー片',
			vi: 'Menu trống'
		},
		reason: {
			en: 'Empty 1-character (“。”) menu/arena placeholder string bank in /MG1/ unused in gameplay.',
			ja: '/MG1/ 内の句点「。」のみを含む未使用のメニュー・闘技場用スタブファイルです。',
			vi: 'Tệp menu trống trong thư mục /MG1/ chỉ chứa đúng 1 dấu chấm câu và không dùng trong game.'
		}
	},
	MG1_GEVMSG05: {
		scope: 'partial',
		unusedRecordIds: [22],
		badge: {
			en: 'Contains Cut Scene (#22)',
			ja: '没シーン含む (#22)',
			vi: 'Chứa cảnh bị cắt (#22)'
		},
		reason: {
			en: 'Partially unused file: Scene #22 (Lord Pyron arresting Flit / portrait EF016 over his bride Carina) is cut from normal gameplay (preceding MB69), while Scene #65559 (General Seamus & Prince Barker before Map 9) is an active story interlude.',
			ja: '一部未使用ファイル：シーン#22（パイロン卿がフリッツを捕縛する場面）は本編未実装の没イベント（MB69の前編）ですが、シーン#65559（第9章前のケイモス将軍とバルカ王子）は本編で使用されます。',
			vi: 'Tệp có 1 phần bị cắt: Cảnh #22 (Lãnh chúa Pyron bắt giam Flit vì giành Carina, phần đầu của MB69) đã bị cắt khỏi game; riêng Cảnh #65559 (Tướng Seamus & Hoàng tử Barker trước C9) vẫn được dùng bình thường.'
		}
	},
	MB1_MB32: {
		scope: 'partial',
		unusedRecordIds: [3, 4, 5, 6, 7],
		badge: {
			en: 'Unlinked House (#3–7)',
			ja: '未接続民家 (#3〜7)',
			vi: 'Nhà chưa gắn (#3–7)'
		},
		reason: {
			en: 'Entries #0–2 are the 3 visitable houses during Map 19 (BM92), whereas entries #3–7 (Luna’s 1,000G Fortune-Teller house reading support compatibility) are not linked to any house tile on Map 19 or any other map.',
			ja: 'エントリ #0〜2 は第19章 (BM92) で訪問可能な民家3軒の会話ですが、#3〜7（1000Gで支援相手を占うルナの占い館）は第19章を含めどのマップにも接続されていない未使用データです。',
			vi: 'Mục #0–2 là 3 căn nhà có thể ghé thăm trong Chương 19 (BM92), còn mục #3–7 (nhà xem bói 1.000G của Luna để xem duyên hỗ trợ) chưa từng được gắn vào ô nhà nào trên Chương 19 hay bản đồ nào khác.'
		}
	},
	MB1_MB22: {
		scope: 'partial',
		unusedRecordIds: [7, 8],
		badge: {
			en: 'Cut Verje Candidates (#7–8)',
			ja: '没加入候補 (#7〜8)',
			vi: 'Ứng viên bị cắt (#7–8)'
		},
		reason: {
			en: 'Entries #0–6 belong to the active post-Map 2 Verje recruitment choice (Narron, Luca, Lee, Ezekiel), while entries #7 (Boyce) and #8 (Teppster) are unselectable cut mercenary/soldier candidates.',
			ja: 'エントリ #0〜6 は第2章クリア後のヴェルジェ仲間選択イベント（ナロン・ルカ・リー・エゼキエル）で使用されますが、#7（ボイス）と #8（テップスター）は選択できない没候補です。',
			vi: 'Mục #0–6 thuộc sự kiện chọn quân tại Verje sau Chương 2 (Narron, Luca, Lee, Ezekiel), còn mục #7 (Boyce) và #8 (Teppster) là 2 ứng viên bị cắt không thể chọn.'
		}
	}
};

export function getUnusedDialogueInfo(fileId: string): UnusedDialogueInfo | null {
	return UNUSED_DIALOGUES[fileId] ?? null;
}

export function isFullyUnusedDialogue(fileId: string): boolean {
	return UNUSED_DIALOGUES[fileId]?.scope === 'full';
}

export function isInUnusedDialogueTab(fileId: string): boolean {
	return Boolean(UNUSED_DIALOGUES[fileId]);
}

export function isUnusedDialogueScene(fileId: string, recordId?: number | null): boolean {
	const info = UNUSED_DIALOGUES[fileId];
	if (!info) return false;
	if (info.scope === 'full') return true;
	return recordId != null && Boolean(info.unusedRecordIds?.includes(recordId));
}

export interface NonMapEncounterInfo {
	category: 'unused' | 'trial' | 'vs' | 'event' | 'skirmish';
	badge: LocalizedText;
	explanation: LocalizedText;
	isUnreferenced: boolean;
}

const UNREFERENCED_UDATAE_STEMS = new Set([
	'UDATAE85',
	'UDATAE86',
	'UDATAE88',
	'UDATAE89',
	'UDATAE90',
	'UDATAE91',
	'UDATAE95',
	'UDATAE96',
	'UDATAE99'
]);

export function describeNonMapEncounter(file: string): NonMapEncounterInfo {
	const clean = file.trim().toUpperCase().replace(/\.DAT$/i, '');

	if (clean.startsWith('UDATAA')) {
		return {
			category: 'unused',
			isUnreferenced: true,
			badge: {
				en: 'Unused / Cut Squad',
				ja: '未使用部隊データ',
				vi: 'Đội hình bị cắt'
			},
			explanation: {
				en: `Not a playable story map — ${clean}.DAT is an internal unreferenced special/cut enemy roster on the PS1 disc (viewable in Unused → Units).`,
				ja: `攻略マップではありません — ${clean}.DAT はディスク内に残された本編未登場の特殊／未使用部隊データです（「未使用データ → ユニット」で確認可能）。`,
				vi: `Không phải bản đồ cốt truyện — ${clean}.DAT là tệp đội hình đặc biệt/bị cắt không được gọi trong game (có thể xem thêm ở mục Dữ liệu ẩn → Đơn vị).`
			}
		};
	}

	if (clean.startsWith('UDATAS')) {
		return {
			category: 'unused',
			isUnreferenced: true,
			badge: {
				en: 'Unused Event Squad',
				ja: '未使用イベント部隊',
				vi: 'Đội sự kiện chưa dùng'
			},
			explanation: {
				en: `Not a playable chapter map — ${clean}.DAT is an unreferenced story-event unit roster stored on disc.`,
				ja: `攻略マップではありません — ${clean}.DAT は本編から参照されていないイベント用部隊データです。`,
				vi: `Không phải bản đồ chơi — ${clean}.DAT là tệp đội hình sự kiện chưa từng được kích hoạt trên đĩa.`
			}
		};
	}

	if (clean.startsWith('UDATAT')) {
		return {
			category: 'trial',
			isUnreferenced: false,
			badge: {
				en: 'Trial Map Mode',
				ja: 'トライアルモード',
				vi: 'Chế độ Thử thách'
			},
			explanation: {
				en: `Not a main campaign map — ${clean}.DAT is a post-game / bonus Trial Map preset squad.`,
				ja: `本編マップではありません — ${clean}.DAT はクリア後おまけ・トライアルマップ用の登録部隊です。`,
				vi: `Không thuộc chiến dịch chính — ${clean}.DAT là đội hình mẫu cho chế độ Trial Map / Thử thách.`
			}
		};
	}

	if (clean.startsWith('UDATAV')) {
		return {
			category: 'vs',
			isUnreferenced: false,
			badge: {
				en: '2P VS Mode',
				ja: '2P対戦モード',
				vi: 'Đấu trường 2P VS'
			},
			explanation: {
				en: `Not a campaign map — ${clean}.DAT is a 2-Player Versus Mode preset team.`,
				ja: `本編マップではありません — ${clean}.DAT は2人対戦（VS）モード用のプリセット部隊です。`,
				vi: `Không phải bản đồ cốt truyện — ${clean}.DAT là đội hình có sẵn trong chế độ Đối kháng 2 người chơi (VS Mode).`
			}
		};
	}

	if (clean.startsWith('UDATAE')) {
		if (UNREFERENCED_UDATAE_STEMS.has(clean)) {
			return {
				category: 'unused',
				isUnreferenced: true,
				badge: {
					en: 'Unused Spawn Squad',
					ja: '未使用増援データ',
					vi: 'Tiếp viện bị cắt'
				},
				explanation: {
					en: `Not tied to any active map — ${clean}.DAT is an unreferenced event reinforcement roster on the disc.`,
					ja: `実戦マップ未紐付け — ${clean}.DAT はイベントから呼び出されない未使用の増援部隊データです。`,
					vi: `Không gắn với bản đồ nào — ${clean}.DAT là tệp đội hình tiếp viện sự kiện không được sử dụng trên đĩa.`
				}
			};
		}
		return {
			category: 'event',
			isUnreferenced: false,
			badge: {
				en: 'Event / Cutscene Squad',
				ja: 'イベント・増援データ',
				vi: 'Đội Sự kiện / Tiếp viện'
			},
			explanation: {
				en: `Internal script roster (${clean}.DAT) spawned dynamically by cutscenes, choices, or mid-battle reinforcements rather than a map’s fixed initial table.`,
				ja: `初期配置ではなく、幕間イベント・選択肢・途中増援スクリプトから動的に読み込まれる内部部隊データ（${clean}.DAT）です。`,
				vi: `Dữ liệu đội hình nội bộ (${clean}.DAT) được gọi động qua cắt cảnh, lựa chọn hoặc quân tiếp viện giữa màn thay vì danh sách quân cố định của bản đồ.`
			}
		};
	}

	if (clean.startsWith('UDATAD') || clean.startsWith('UDATAG')) {
		return {
			category: 'event',
			isUnreferenced: false,
			badge: {
				en: 'Recruitment / Guest Pool',
				ja: '加入・仲間選択枠',
				vi: 'Nhóm chiêu mộ'
			},
			explanation: {
				en: `Internal unit stat template (${clean}.DAT) loaded when selecting or recruiting party members during story interludes.`,
				ja: `物語の仲間選択・加入イベント時に参照される初期ステータス用データ（${clean}.DAT）です。`,
				vi: `Bảng dữ liệu chỉ số mẫu (${clean}.DAT) được nạp khi chọn hoặc thu phục đồng minh trong các phân cảnh chuyển tiếp.`
			}
		};
	}

	return {
		category: 'skirmish',
		isUnreferenced: false,
		badge: {
			en: 'World Skirmish / Arena',
			ja: '遭遇戦・特殊マップ',
			vi: 'Tái chiến / Đặc biệt'
		},
		explanation: {
			en: `Shared world-map skirmish, tower, or dungeon encounter roster (${clean}.DAT) not bound to a single numbered campaign map.`,
			ja: `特定の本編章に固定されないワールドマップ遭遇戦・塔・ダンジョン用の共有敵部隊データ（${clean}.DAT）です。`,
			vi: `Dữ liệu đội hình tái chiến bản đồ thế giới, tháp hoặc hầm ngục (${clean}.DAT), không cố định ở một chương cốt truyện duy nhất.`
		}
	};
}
