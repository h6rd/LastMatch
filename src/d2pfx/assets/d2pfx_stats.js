(function () {
	var context = $.GetContextPanel();

	var NOW_PLAYING_URL = 'http://127.0.0.1:8765/np.png';
	var NOW_PLAYING_INTERVAL = 3.0;

	var stats = [
		{ source: 'CommunicationScoreLabel', token: '{d:communication_score}', target: 'D2PCommValue' },
		{ source: 'BehaviorScoreLabel', token: '{d:behavior_score}', target: 'D2PBehaviorValue' },
		{ source: 'MMRNumber', token: '#ranked_mmr_value', target: 'D2PMMRValue' }
	];

	function getRoot() {
		var panel = context;
		while (panel.GetParent()) {
			panel = panel.GetParent();
		}
		return panel;
	}

	function update() {
		if (!context.IsValid()) {
			return;
		}

		var root = getRoot();

		stats.forEach(function (stat) {
			var source = root.FindChildTraverse(stat.source);
			var target = context.FindChildTraverse(stat.target);

			if (!source || !target) {
				return;
			}

			var value = $.Localize(stat.token, source);

			if (value && value.indexOf('{') === -1 && /[1-9]/.test(value)) {
				target.text = value;
			}
		});

		$.Schedule(1.0, update);
	}

	function preload() {
		var root = getRoot();

		if (root.GetAttributeInt('d2p_preloaded', 0) === 1) {
			return;
		}

		root.SetAttributeInt('d2p_preloaded', 1);

		$.DispatchEvent('DOTAShowLocalShowcasePage');

		$.Schedule(1.5, function () {
			$.DispatchEvent('DOTAShowProfileBattleStatsPage');
		});

		$.Schedule(3.0, function () {
			$.DispatchEvent('DOTAShowHomePage');
		});
	}

	var nowPlayingUseB = false;

	function pollNowPlaying() {
		if (!context.IsValid()) {
			return;
		}

		var imageA = context.FindChildTraverse('D2PNPImageA');
		var imageB = context.FindChildTraverse('D2PNPImageB');
		var card = context.FindChildTraverse('D2PCard');

		if (imageA && imageB && card) {
			var target = nowPlayingUseB ? imageB : imageA;
			var other = nowPlayingUseB ? imageA : imageB;

			target.SetImage(NOW_PLAYING_URL + '?t=' + Date.now());

			$.Schedule(0.8, function () {
				if (!card.IsValid() || !target.IsValid() || !other.IsValid()) {
					return;
				}

				var width = target.contentwidth;
				var active = typeof width !== 'number' || width > 100;

				$.Msg('d2pfx_np width=' + width + ' type=' + (typeof width) + ' active=' + active);

				card.SetHasClass('D2PNPActive', active);

				if (active) {
					target.AddClass('D2PFront');
					other.RemoveClass('D2PFront');
					nowPlayingUseB = !nowPlayingUseB;
				} else {
					target.RemoveClass('D2PFront');
					other.RemoveClass('D2PFront');
				}
			});
		} else {
			$.Msg('d2pfx_np panels missing a=' + !!imageA + ' b=' + !!imageB + ' card=' + !!card);
		}

		$.Schedule(NOW_PLAYING_INTERVAL, pollNowPlaying);
	}

	$.Schedule(0.5, update);
	$.Schedule(5.0, preload);

	if (NOW_PLAYING_URL) {
		$.Schedule(1.0, pollNowPlaying);
	}
})();

