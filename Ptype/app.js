/* Basic chat interactions */
(function () {
	const messages = document.getElementById('messages');
	const form = document.getElementById('composer');
	const input = document.getElementById('input');
	const typing = document.getElementById('typing');
	const newChatBtn = document.getElementById('new-chat');
	const exportBtn = document.getElementById('export-chat');
	const convoList = document.getElementById('convo-list');
	const clearConvosBtn = document.getElementById('clear-convos');

	// Chat history management
	let currentConversationId = null;
	let conversations = JSON.parse(localStorage.getItem('conversations') || '{}');

	function nowTime() {
		return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
	}

	function generateConversationId() {
		return 'conv_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
	}

	function saveConversations() {
		localStorage.setItem('conversations', JSON.stringify(conversations));
	}

	function createConversation() {
		const id = generateConversationId();
		const conversation = {
			id: id,
			title: 'New Chat',
			messages: [],
			createdAt: new Date().toISOString(),
			updatedAt: new Date().toISOString()
		};
		conversations[id] = conversation;
		saveConversations();
		return conversation;
	}

	function updateConversationTitle(conversationId, title) {
		if (conversations[conversationId]) {
			conversations[conversationId].title = title;
			conversations[conversationId].updatedAt = new Date().toISOString();
			saveConversations();
		}
	}

	function addMessageToConversation(conversationId, role, content) {
		if (conversations[conversationId]) {
			const message = {
				role: role,
				content: content,
				timestamp: new Date().toISOString()
			};
			conversations[conversationId].messages.push(message);
			conversations[conversationId].updatedAt = new Date().toISOString();
			saveConversations();
		}
	}

	function renderConversationList() {
		convoList.innerHTML = '';
		const sortedConvs = Object.values(conversations).sort((a, b) => 
			new Date(b.updatedAt) - new Date(a.updatedAt)
		);
		
		sortedConvs.forEach(conv => {
			const li = document.createElement('li');
			li.className = 'convo-item';
			if (conv.id === currentConversationId) {
				li.classList.add('active');
			}
			li.innerHTML = `
				<button class="convo-btn" data-conv-id="${conv.id}">
					<div class="convo-title">${conv.title}</div>
					<div class="convo-time">${new Date(conv.updatedAt).toLocaleDateString()}</div>
				</button>
			`;
			convoList.appendChild(li);
		});
	}

	function loadConversation(conversationId) {
		const conversation = conversations[conversationId];
		if (!conversation) return;

		currentConversationId = conversationId;
		messages.innerHTML = '';
		
		conversation.messages.forEach(msg => {
			const msgEl = createMessageElement(msg.role, msg.content);
			messages.appendChild(msgEl);
		});
		
		renderConversationList();
		scrollToBottom();
	}

	function startNewConversation() {
		const conversation = createConversation();
		currentConversationId = conversation.id;
		messages.innerHTML = '';
		
		const hello = createMessageElement('assistant', 'New chat started. How can I help?');
		messages.appendChild(hello);
		addMessageToConversation(conversation.id, 'assistant', 'New chat started. How can I help?');
		
		renderConversationList();
		scrollToBottom();
	}

	function autoGrow(el) {
		el.style.height = 'auto';
		el.style.height = Math.min(el.scrollHeight, 160) + 'px';
	}

	function scrollToBottom() {
		messages.scrollTop = messages.scrollHeight;
	}

	function createMessageElement(role, text) {
		const li = document.createElement('li');
		li.className = `msg msg-${role}`;
		li.innerHTML = `
			<div class="avatar">${role === 'assistant' ? 'A' : 'U'}</div>
			<div class="bubble">
				<div class="meta"><span class="name">${role === 'assistant' ? 'Agent' : 'You'}</span><span class="time">${nowTime()}</span></div>
				<div class="content"></div>
			</div>
		`;
		li.querySelector('.content').textContent = text;
		return li;
	}

	async function callBackend(userText) {
		typing.classList.remove('hidden');
		// Prepare a short conversation history (last 6 exchanges) to improve coherence
		let history = [];
		try {
			if (currentConversationId && conversations[currentConversationId]) {
				const msgs = conversations[currentConversationId].messages || [];
				// Map to OpenAI-style roles
				history = msgs.slice(-6).map(m => ({
					role: m.role === 'assistant' ? 'assistant' : 'user',
					content: m.content
				}));
			}
		} catch (_) { history = []; }
		const resp = await fetch('http://127.0.0.1:5050/chat', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ message: userText, timestamp: new Date().toISOString(), history })
		});
		if (!resp.ok) {
			const err = await resp.text();
			throw new Error(err || 'Request failed');
		}
		const data = await resp.json();
		if (data.error) throw new Error(data.error);
		return data.reply || '';
	}

	async function callSignal(userText) {
		const resp = await fetch('http://127.0.0.1:5050/signal', {
			method: 'POST', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ message: userText })
		});
		if (!resp.ok) throw new Error(await resp.text());
		const data = await resp.json();
		if (data.error) throw new Error(data.error);
		// Prefer backend-crafted explanatory reply; fallback to compact line
		if (data.reply) return data.reply;
		const a = data.analysis;
		return `${data.symbol}: ${a.signal.toUpperCase()} | trend ${a.trend} | close $${a.close.toFixed(4)} | SMA50 $${a.sma50.toFixed(4)} | SMA200 $${a.sma200.toFixed(4)} | ATR ${a.atr_pct.toFixed(2)}% | S ${a.support.toFixed(4)} / R ${a.resistance.toFixed(4)}`;
	}

	async function callBacktest(userText) {
		const resp = await fetch('http://127.0.0.1:5050/backtest', {
			method: 'POST', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ message: userText })
		});
		if (!resp.ok) throw new Error(await resp.text());
		const data = await resp.json();
		if (data.error) throw new Error(data.error);
		return data.summary;
	}

	function normalize(text) {
		return text.toLowerCase().replace(/\s+/g, ' ').trim();
	}

	// Extract a crypto symbol/name from free text and map to a standardized symbol
	function extractSymbolFromText(userText) {
		const text = (userText || '').toLowerCase();
		// Try explicit XYZ/USDT
		let m = text.match(/\b([a-z]{2,10})\s*\/?\s*usdt\b/);
		if (m) return m[1].toUpperCase();
		// Tokenize
		const tokens = (text.match(/[a-z]{2,12}/g) || []).filter(Boolean);
		const stop = new Set(['what','whats','the','latest','price','current','recent','please','pls','of','a','an','is','for','and','coin','token','how','much','should','buy','sell','hold','hodl','time','to','good','bad','investment','now','recommend','recommendation']);
		const aliasMap = {
			'bitcoin':'BTC','btc':'BTC', 'ethereum':'ETH','eth':'ETH', 'solana':'SOL','sol':'SOL', 'cardano':'ADA','ada':'ADA',
			'matic':'MATIC','polygon':'MATIC', 'avalanche':'AVAX','avax':'AVAX', 'polkadot':'DOT','dot':'DOT', 'chainlink':'LINK','link':'LINK',
			'dogecoin':'DOGE','doge':'DOGE', 'xrp':'XRP', 'arb':'ARB', 'op':'OP', 'trx':'TRX', 'atom':'ATOM', 'ltc':'LTC', 'pepe':'PEPE', 'shib':'SHIB',
			'uni':'UNI','uniswap':'UNI', 'aave':'AAVE', 'compound':'COMP','comp':'COMP', 'sushi':'SUSHI','sushiswap':'SUSHI', 'crv':'CRV','curve':'CRV',
			'1inch':'1INCH', 'yearn':'YFI','yfi':'YFI', 'balancer':'BAL','bal':'BAL', 'synthetix':'SNX','snx':'SNX', 'maker':'MKR','mkr':'MKR'
		};
		for (const tok of tokens) {
			if (stop.has(tok)) continue;
			if (aliasMap[tok]) return aliasMap[tok];
		}
		return '';
	}

	function generateTradingScenarios(symbol, currentPrice, change24h) {
		const isPositive = change24h > 0;
		const volatility = Math.abs(change24h);
		
		// Calculate potential scenarios based on current data
		const bullishTarget = currentPrice * (1 + (volatility * 2));
		const bearishTarget = currentPrice * (1 - (volatility * 1.5));
		const neutralRange = [currentPrice * 0.95, currentPrice * 1.05];
		
		// Determine probability based on current momentum
		let bullishProb = 40;
		let bearishProb = 35;
		let neutralProb = 25;
		
		if (isPositive && volatility > 5) {
			bullishProb = 55;
			bearishProb = 25;
			neutralProb = 20;
		} else if (!isPositive && volatility > 5) {
			bullishProb = 25;
			bearishProb = 55;
			neutralProb = 20;
		}
		
		return `📊 ${symbol} SCENARIO ANALYSIS (Current: $${currentPrice.toLocaleString()}, 24h: ${change24h >= 0 ? '+' : ''}${change24h.toFixed(2)}%)

🟢 BULLISH SCENARIO (${bullishProb}% probability)
• Price Target: $${bullishTarget.toLocaleString()} (+${((bullishTarget/currentPrice-1)*100).toFixed(1)}%)
• Timeframe: 1-2 weeks
• Catalysts: Breakout momentum, institutional buying, positive news
• Risk: FOMO-driven pump, potential reversal

🔴 BEARISH SCENARIO (${bearishProb}% probability)  
• Price Target: $${bearishTarget.toLocaleString()} (${((bearishTarget/currentPrice-1)*100).toFixed(1)}%)
• Timeframe: 3-7 days
• Catalysts: Profit-taking, market correction, negative sentiment
• Risk: Oversold bounce, accumulation opportunity

⚪ NEUTRAL SCENARIO (${neutralProb}% probability)
• Range: $${neutralRange[0].toLocaleString()} - $${neutralRange[1].toLocaleString()}
• Timeframe: 1-2 weeks
• Catalysts: Consolidation, low volatility, indecision
• Risk: Breakout in either direction

🎯 STRATEGIC RECOMMENDATION:
${isPositive ? 
	`Current momentum suggests cautious optimism. Consider partial profit-taking at $${(currentPrice * 1.15).toLocaleString()} with stop-loss at $${(currentPrice * 0.92).toLocaleString()}.` :
	`Current weakness presents potential accumulation opportunity. Consider DCA entry with stop-loss at $${(currentPrice * 0.88).toLocaleString()}.`
}

⚠️ Risk Management: Never risk more than 2-3% of portfolio on single position.`;
	}

	function generateMarketAnalysis(symbol, currentPrice, change24h) {
		const isPositive = change24h > 0;
		const volatility = Math.abs(change24h);
		const isHighVol = volatility > 8;
		const isLowVol = volatility < 2;
		
		// Determine market structure based on price action
		let marketStructure = "CONSOLIDATION";
		let structureProb = 40;
		
		if (isPositive && isHighVol) {
			marketStructure = "BREAKOUT";
			structureProb = 60;
		} else if (!isPositive && isHighVol) {
			marketStructure = "BREAKDOWN";
			structureProb = 60;
		} else if (isLowVol) {
			marketStructure = "ACCUMULATION";
			structureProb = 70;
		}
		
		// Calculate key levels
		const resistance = currentPrice * 1.08;
		const support = currentPrice * 0.92;
		const strongResistance = currentPrice * 1.15;
		const strongSupport = currentPrice * 0.85;
		
		return `📈 ${symbol} MARKET ANALYSIS (Current: $${currentPrice.toLocaleString()}, 24h: ${change24h >= 0 ? '+' : ''}${change24h.toFixed(2)}%)

🎯 MARKET STRUCTURE: ${marketStructure} (${structureProb}% confidence)
${marketStructure === 'BREAKOUT' ? '• Momentum building, potential for continuation' : 
  marketStructure === 'BREAKDOWN' ? '• Selling pressure, potential for further decline' :
  marketStructure === 'ACCUMULATION' ? '• Smart money building positions, prepare for move' :
  '• Range-bound action, waiting for catalyst'}

📊 KEY LEVELS:
• Resistance: $${resistance.toLocaleString()} (${((resistance/currentPrice-1)*100).toFixed(1)}%)
• Support: $${support.toLocaleString()} (${((support/currentPrice-1)*100).toFixed(1)}%)
• Strong Resistance: $${strongResistance.toLocaleString()} (${((strongResistance/currentPrice-1)*100).toFixed(1)}%)
• Strong Support: $${strongSupport.toLocaleString()} (${((strongSupport/currentPrice-1)*100).toFixed(1)}%)

🔮 SCENARIO PROBABILITIES:
${isPositive ? 
	`• Continuation: 45% (target: $${(currentPrice * 1.12).toLocaleString()})
• Pullback: 35% (target: $${(currentPrice * 0.95).toLocaleString()})
• Consolidation: 20% (range: $${(currentPrice * 0.97).toLocaleString()} - $${(currentPrice * 1.03).toLocaleString()})` :
	`• Further Decline: 45% (target: $${(currentPrice * 0.88).toLocaleString()})
• Bounce: 35% (target: $${(currentPrice * 1.05).toLocaleString()})
• Consolidation: 20% (range: $${(currentPrice * 0.97).toLocaleString()} - $${(currentPrice * 1.03).toLocaleString()})`
}

⚡ VOLATILITY ASSESSMENT: ${isHighVol ? 'HIGH' : isLowVol ? 'LOW' : 'MODERATE'}
${isHighVol ? '• Expect continued sharp moves, use wider stops' :
  isLowVol ? '• Low volatility suggests potential breakout coming' :
  '• Normal volatility, standard risk management applies'}

🎯 STRATEGIC OUTLOOK:
${marketStructure === 'BREAKOUT' ? 
	`Bullish momentum suggests targeting $${(currentPrice * 1.15).toLocaleString()} with stop at $${(currentPrice * 0.93).toLocaleString()}.` :
	marketStructure === 'BREAKDOWN' ?
	`Bearish pressure suggests targeting $${(currentPrice * 0.87).toLocaleString()} with stop at $${(currentPrice * 1.07).toLocaleString()}.` :
	`Range-bound action suggests buying dips to $${support.toLocaleString()} and selling rallies to $${resistance.toLocaleString()}.`
}

⚠️ Risk: Market structure can change quickly. Monitor volume for confirmation.`;
	}

	// Debug function to help with pattern matching
	function debugPatternMatching(t, userText) {
		console.log('Debug - Normalized text:', t);
		console.log('Debug - Original text:', userText);
		
		// Test buy/sell patterns
		const buySellPatterns = [
			/should i buy/,
			/should i sell/,
			/buy now/,
			/sell now/,
			/time to buy/,
			/time to sell/,
			/is it good to buy/,
			/is it good to sell/,
			/worth buying/,
			/worth selling/,
			/buy or sell/,
			/pump or dump/,
			/hodl or sell/,
			/hold or sell/,
			/what do you suggest/,
			/what would you suggest/,
			/what's your suggestion/,
			/any suggestions/,
			/give me advice/,
			/what advice/,
			/recommend/,
			/recommendation/,
			/what should/,
			/what would you do/,
			/your opinion/,
			/your take/,
			/what do you think/
		];
		
		buySellPatterns.forEach((pattern, index) => {
			if (pattern.test(t)) {
				console.log(`Debug - Matched pattern ${index}:`, pattern);
			}
		});
	}

	async function getBtcPrice() {
		const r = await fetch('https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT');
		if (!r.ok) throw new Error('Failed to fetch BTC price');
		const j = await r.json();
		const price = Number(j.price);
		return isFinite(price) ? price : Number(j.price);
	}

	async function getCryptoPrice(symbol) {
		try {
			const r = await fetch(`https://api.binance.com/api/v3/ticker/price?symbol=${symbol.toUpperCase()}USDT`);
			if (!r.ok) throw new Error('Failed to fetch price');
			const j = await r.json();
			return Number(j.price);
		} catch (_) {
			return null;
		}
	}

	async function getCryptoData(symbol) {
		try {
			const r = await fetch(`https://api.binance.com/api/v3/ticker/24hr?symbol=${symbol.toUpperCase()}USDT`);
			if (!r.ok) throw new Error('Failed to fetch data');
			const j = await r.json();
			return {
				price: Number(j.lastPrice),
				change: Number(j.priceChange),
				changePercent: Number(j.priceChangePercent),
				volume: Number(j.volume),
				high: Number(j.highPrice),
				low: Number(j.lowPrice)
			};
		} catch (_) {
			return null;
		}
	}

	async function handleCryptoQuestions(t, userText) {
		// Debug pattern matching
		debugPatternMatching(t, userText);
		
		// Enhanced buy/sell decision patterns - check these first
		if (/(should i buy|should i sell|buy now|sell now|time to buy|time to sell|is it good to buy|is it good to sell|worth buying|worth selling|buy or sell|pump or dump|hodl or sell|hold or sell|should i invest|invest now|good investment|bad investment|buy the dip|sell the pump|take profit|cut losses)/.test(t) || 
			(/\bshould\b/.test(t) && /(crypto|bitcoin|btc|ethereum|eth|coin|token|altcoin|defi|nft|blockchain)/.test(t)) ||
			/(what do you suggest|what would you suggest|what's your suggestion|any suggestions|give me advice|what advice|recommend|recommendation|what should|what would you do|your opinion|your take|what do you think)/.test(t)) {
			
			// Ensure a specific coin is provided, otherwise ask for clarification
			const requested = extractSymbolFromText(userText);
			if (!requested) {
				return "What coin do you mean my guy";
			}

			// Try to get current market data for the requested coin plus BTC/ETH context
			let marketContext = "";
			let btcData = null;
			let ethData = null;
			let target = requested;
			let targetData = null;
			
			try {
				btcData = await getCryptoData('BTC');
				ethData = await getCryptoData('ETH');
				targetData = await getCryptoData(target);
				if (target && targetData) {
					const tChange = targetData.changePercent >= 0 ? '+' : '';
					marketContext += `\n\n📊 ${target} Snapshot: $${targetData.price.toLocaleString()} (${tChange}${targetData.changePercent.toFixed(2)}%)`;
				}
				if (btcData && ethData) {
					const btcChange = btcData.changePercent >= 0 ? '+' : '';
					const ethChange = ethData.changePercent >= 0 ? '+' : '';
					marketContext += `\nBTC: $${btcData.price.toLocaleString()} (${btcChange}${btcData.changePercent.toFixed(2)}%)\nETH: $${ethData.price.toLocaleString()} (${ethChange}${ethData.changePercent.toFixed(2)}%)`;
				}
			} catch (error) {
				console.log('API fetch failed, using fallback responses:', error);
				marketContext = "\n\n📊 Market Context: API temporarily unavailable, using general analysis";
			}

			// Enhanced analysis with pattern recognition
			let analysis = "";
			if (targetData) {
				const tTrend = targetData.changePercent > 2 ? "bullish" : targetData.changePercent < -2 ? "bearish" : "sideways";
				analysis = `\n\n🔍 ${target} Analysis:\n`;
				analysis += `• ${target} momentum: ${tTrend} (${targetData.changePercent >= 0 ? '+' : ''}${targetData.changePercent.toFixed(2)}%)\n`;
				analysis += `• Volume: ${(targetData.volume / 1000000).toFixed(1)}M\n`;
				analysis += `• Range: High $${targetData.high.toFixed(4)} / Low $${targetData.low.toFixed(4)}\n`;
				if (btcData && ethData) {
					analysis += `• Market backdrop: ${btcData.changePercent > 0 && ethData.changePercent > 0 ? 'broad risk-on' : btcData.changePercent < 0 && ethData.changePercent < 0 ? 'risk-off' : 'mixed'}\n`;
				}
			} else if (btcData && ethData) {
				const btcTrend = btcData.changePercent > 2 ? "bullish" : btcData.changePercent < -2 ? "bearish" : "sideways";
				const ethTrend = ethData.changePercent > 2 ? "bullish" : ethData.changePercent < -2 ? "bearish" : "sideways";
				
				analysis = `\n\n🔍 Pattern Recognition Analysis:\n`;
				analysis += `• BTC showing ${btcTrend} momentum (${btcData.changePercent >= 0 ? '+' : ''}${btcData.changePercent.toFixed(2)}%)\n`;
				analysis += `• ETH showing ${ethTrend} momentum (${ethData.changePercent >= 0 ? '+' : ''}${ethData.changePercent.toFixed(2)}%)\n`;
				analysis += `• Volume: ${btcData.volume > 1000000 ? 'High' : 'Normal'} (${(btcData.volume/1000000).toFixed(1)}M)\n`;
				analysis += `• Market sentiment: ${btcData.changePercent > 0 && ethData.changePercent > 0 ? 'Positive' : btcData.changePercent < 0 && ethData.changePercent < 0 ? 'Negative' : 'Mixed'}\n`;
			} else {
				analysis = `\n\n🔍 General Market Analysis:\n• Market is typically volatile - expect 5-15% daily swings\n• Crypto markets are 24/7 - always moving\n• Fear and greed drive short-term price action\n• Long-term trends matter more than daily noise\n`;
			}

			const framework = (
				`Here's my analysis and suggestions for ${target}! 😅${marketContext}${analysis}\n\n` +
				`💡 My Recommendation Framework (educational, not financial advice):\n` +
				`• Position sizing: Start with 1-2% of portfolio\n` +
				`• Strategy: ${targetData && targetData.changePercent < -3 ? 'Consider DCA on dips' : 'DCA regularly regardless of price'}\n` +
				`• Risk: ${targetData && Math.abs(targetData.changePercent) > 5 ? 'High volatility' : 'Normal crypto volatility'}\n` +
				`• Stops: Set 10-15% below entry; adjust to volatility\n`
			);
			return framework;
		}

		// Price lookup for arbitrary coin mention: price/worth/value + symbol detected
		if (/(price|worth|value)/.test(t)) {
			const sym = extractSymbolFromText(userText);
			if (!sym) return "What coin do you mean my guy";
			try {
				const data = await getCryptoData(sym);
				if (!data) throw new Error('no data');
				const changeEmoji = data.changePercent >= 0 ? '📈' : '📉';
				return `${sym} Price: $${data.price.toLocaleString(undefined, { maximumFractionDigits: 4 })} ${changeEmoji}\n` +
					   `24h Change: ${data.changePercent >= 0 ? '+' : ''}${data.changePercent.toFixed(2)}%\n` +
					   `High: $${data.high.toFixed(4)} | Low: $${data.low.toFixed(4)}`;
			} catch (_) {
				return `Couldn't fetch ${sym} price right now.`;
			}
		}

		// Volume / liquidity request for a specific coin
		if (/(volume|\bmkt cap\b|market cap|liquidity|\bvol\b)/.test(t)) {
			const sym = extractSymbolFromText(userText);
			if (!sym) return "What coin do you mean my guy";
			try {
				// Fetch merged market info from backend
				const r = await fetch('http://127.0.0.1:5050/marketinfo', {
					method: 'POST', headers: { 'Content-Type': 'application/json' },
					body: JSON.stringify({ message: sym })
				});
				if (!r.ok) throw new Error(await r.text());
				const j = await r.json();
				let parts = [];
				if (typeof j.price === 'number') parts.push(`Price: $${j.price.toLocaleString(undefined, { maximumFractionDigits: 6 })}`);
				if (typeof j.change_percent === 'number') parts.push(`24h ${j.change_percent >= 0 ? '+' : ''}${j.change_percent.toFixed(2)}%`);
				if (typeof j.market_cap === 'number') {
					const cap = j.market_cap;
					let capStr = cap >= 1e9 ? `$${(cap/1e9).toFixed(2)}B` : cap >= 1e6 ? `$${(cap/1e6).toFixed(2)}M` : `$${cap.toLocaleString()}`;
					parts.push(`Mkt Cap: ${capStr}`);
				}
				if (typeof j.circulating_supply === 'number') parts.push(`Circ: ${j.circulating_supply.toLocaleString()}`);
				if (typeof j.total_supply === 'number') parts.push(`Total: ${j.total_supply.toLocaleString()}`);
				if (typeof j.fdv === 'number') parts.push(`FDV: $${(j.fdv/1e9).toFixed(2)}B`);
				if (parts.length === 0) return `No market data for ${sym}`;
				return `${sym} — ${parts.join(' | ')}`;
			} catch (e) {
				console.error(`Market data fetch error for ${sym}:`, e);
				return `Couldn't fetch market data for ${sym}. Error: ${e.message || 'Unknown error'}`;
			}
		}

		// News / trend / sentiment: ensure coin specified, otherwise clarify
		if (/(news|trend|sentiment)/.test(t)) {
			const sym = extractSymbolFromText(userText);
			if (!sym) return "What coin do you mean my guy";
			return `I can summarize ${sym} ${t.includes('news') ? 'news' : t.includes('sentiment') ? 'sentiment' : 'trend'} when the backend is reachable. Try asking again in a moment.`;
		}

		// Price queries
		if (/(btc|bitcoin).*price|price.*(btc|bitcoin)/.test(t)) {
			try {
				const price = await getBtcPrice();
				return `Current BTC price (Binance): $${price.toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
			} catch (error) {
				console.log('BTC price fetch failed:', error);
				return "I couldn't reach Binance for the price just now. Try checking CoinGecko or another price tracker! 📊";
			}
		}

		// General crypto price queries
		const priceMatch = t.match(/(?:price|cost|value).*?(?:of\s+)?(eth|ethereum|btc|bitcoin|sol|solana|ada|cardano|matic|polygon|avax|avalanche|dot|polkadot|link|chainlink|uni|uniswap|aave|compound|sushi|sushiswap|crv|curve|1inch|yearn|yfi|balancer|bal|synthetix|snx|maker|mkr|aave|compound|comp|sushi|sushiswap|crv|curve|1inch|yearn|yfi|balancer|bal|synthetix|snx|maker|mkr)/i);
		if (priceMatch) {
			const symbol = priceMatch[1];
			const symbolMap = {
				'eth': 'ETH', 'ethereum': 'ETH',
				'btc': 'BTC', 'bitcoin': 'BTC',
				'sol': 'SOL', 'solana': 'SOL',
				'ada': 'ADA', 'cardano': 'ADA',
				'matic': 'MATIC', 'polygon': 'MATIC',
				'avax': 'AVAX', 'avalanche': 'AVAX',
				'dot': 'DOT', 'polkadot': 'DOT',
				'link': 'LINK', 'chainlink': 'LINK',
				'uni': 'UNI', 'uniswap': 'UNI',
				'aave': 'AAVE',
				'compound': 'COMP', 'comp': 'COMP',
				'sushi': 'SUSHI', 'sushiswap': 'SUSHI',
				'crv': 'CRV', 'curve': 'CRV',
				'1inch': '1INCH',
				'yearn': 'YFI', 'yfi': 'YFI',
				'balancer': 'BAL', 'bal': 'BAL',
				'synthetix': 'SNX', 'snx': 'SNX',
				'maker': 'MKR', 'mkr': 'MKR'
			};
			const mappedSymbol = symbolMap[symbol.toLowerCase()];
			if (mappedSymbol) {
				try {
					const data = await getCryptoData(mappedSymbol);
					if (data) {
						const changeEmoji = data.changePercent >= 0 ? '📈' : '📉';
						return `${mappedSymbol} Price: $${data.price.toLocaleString(undefined, { maximumFractionDigits: 4 })} ${changeEmoji}\n` +
							   `24h Change: ${data.changePercent >= 0 ? '+' : ''}${data.changePercent.toFixed(2)}%\n` +
							   `Volume: ${(data.volume / 1000000).toFixed(2)}M\n` +
							   `High: $${data.high.toFixed(4)} | Low: $${data.low.toFixed(4)}`;
					}
				} catch (error) {
					console.log('Crypto price fetch failed:', error);
					return `I couldn't fetch ${mappedSymbol} price right now. Try checking CoinGecko, CoinMarketCap, or your exchange! 📊`;
				}
			}
		}

		// Market analysis and trends
		if (/(market|trend|analysis|bullish|bearish|pump|dump|crash|rally)/.test(t)) {
			const sym = extractSymbolFromText(userText);
			if (!sym) return "What specific coin or market are you asking about? I need to know the asset to provide a proper market analysis.";
			
			// Get current market data for analysis
			try {
				const r = await fetch('http://127.0.0.1:5050/marketinfo', {
					method: 'POST', headers: { 'Content-Type': 'application/json' },
					body: JSON.stringify({ message: sym })
				});
				if (r.ok) {
					const data = await r.json();
					const price = data.price;
					const change = data.change_percent;
					
					// Generate market analysis scenarios
					const marketAnalysis = generateMarketAnalysis(sym, price, change);
					return marketAnalysis;
				}
			} catch (e) {
				console.error('Error fetching market data for analysis:', e);
			}
			
			// Fallback if no market data
			return `I need current market data for ${sym} to give you a proper market analysis. Try asking again in a moment.`;
		}

		// Trading advice and recommendations - Enhanced patterns (no global BTC/ETH context)
		if (/(should i|buy|sell|hold|hodl|trade|invest|position|entry|exit|purchase|acquire|dump|pump|fomo|fear|greed|market cap|mcap|ath|atl|bull|bear|long|short|leverage|margin)/.test(t)) {
			const sym = extractSymbolFromText(userText);
			if (!sym) return "What coin are you asking about? I need to know the specific asset to give you a proper scenario analysis.";
			
			// Get current market data for analysis
			try {
				const r = await fetch('http://127.0.0.1:5050/marketinfo', {
					method: 'POST', headers: { 'Content-Type': 'application/json' },
					body: JSON.stringify({ message: sym })
				});
				if (r.ok) {
					const data = await r.json();
					const price = data.price;
					const change = data.change_percent;
					
					// Generate scenario-based analysis
					const scenarios = generateTradingScenarios(sym, price, change);
					return scenarios;
				}
			} catch (e) {
				console.error('Error fetching market data for analysis:', e);
			}
			
			// Fallback if no market data
			return `I need current market data for ${sym} to give you a proper scenario analysis. Try asking again in a moment, or be more specific about what you want to know (buy/sell/hold).`;
		}

		// DeFi and protocols
		if (/(defi|yield|farming|staking|liquidity|pool|swap|dex|amm|protocol)/.test(t)) {
			const defiInfo = [
				"DeFi is where the magic happens! ✨ Yield farming, liquidity mining, staking - so many ways to earn. But remember: higher APY = higher risk! Always understand what you're getting into! 🔥",
				"DeFi protocols are the future of finance! 🚀 From Uniswap to Aave, Compound to Yearn - these are building the new financial system. DYOR on each protocol before you interact! 💎",
				"Yield farming can be profitable but risky! 🌾 Always check: 1) Is the protocol audited? 2) What's the TVL? 3) Are there any red flags? 4) Can you afford to lose it? Safety first! 🛡️",
				"Staking is a great way to earn passive income! 💰 But remember: your tokens are locked, there might be slashing risks, and rewards can change. Do your homework! 📚"
			];
			return defiInfo[Math.floor(Math.random() * defiInfo.length)];
		}

		// Security and safety
		if (/(security|safe|wallet|private key|seed|phishing|scam|hack)/.test(t)) {
			const securityTips = [
				"Security is CRUCIAL in crypto! 🔐 Never share your private keys, always double-check addresses, use hardware wallets for large amounts, and beware of phishing sites! Stay safe out there! 🛡️",
				"Your keys, your crypto! 🔑 Never store your seed phrase online, use 2FA everywhere, and always verify you're on the real website. Scammers are everywhere - stay vigilant! 👀",
				"Hardware wallets are your best friend! 💪 Ledger, Trezor - these keep your keys offline and secure. For smaller amounts, mobile wallets work, but never keep everything in one place! 🏦",
				"Common scams to avoid: fake giveaways, phishing emails, fake support, and 'too good to be true' offers. If it sounds too good to be true, it probably is! 🚨"
			];
			return securityTips[Math.floor(Math.random() * securityTips.length)];
		}

		// Technical analysis
		if (/(support|resistance|rsi|macd|bollinger|fibonacci|chart|technical|ta)/.test(t)) {
			const taInfo = [
				"Technical analysis is a tool, not a crystal ball! 📊 Support and resistance levels are key, but remember: TA works until it doesn't. Always combine with fundamental analysis! 🎯",
				"RSI, MACD, Bollinger Bands - these are just tools! 🔧 No indicator is perfect, but together they can help paint a picture. Always consider market context and news! 📈",
				"Chart patterns can be helpful! 📉 But remember: past performance doesn't guarantee future results. Use TA as one piece of the puzzle, not the whole picture! 🧩",
				"Fibonacci retracements are popular! 📐 But they're not magic - they're just mathematical levels that traders watch. Always use multiple timeframes and confirmations! ⏰"
			];
			return taInfo[Math.floor(Math.random() * taInfo.length)];
		}

		// General crypto knowledge
		if (/(what is|explain|how does|blockchain|crypto|cryptocurrency|mining|consensus|proof of work|proof of stake)/.test(t)) {
			const explanations = [
				"Blockchain is the foundation of crypto! 🔗 It's a distributed ledger that's immutable and transparent. Each block contains transactions, and they're chained together cryptographically! 💎",
				"Crypto is digital money that's decentralized! 🚀 No banks, no governments controlling it. It's peer-to-peer, borderless, and runs 24/7. That's the beauty of it! ✨",
				"Mining is how some blockchains secure their network! ⛏️ Miners solve complex puzzles to validate transactions and earn rewards. It's energy-intensive but keeps the network secure! 🔋",
				"Consensus mechanisms keep blockchains honest! 🤝 Proof of Work uses mining, Proof of Stake uses validators. Both aim to prevent double-spending and keep the network secure! 🛡️"
			];
			return explanations[Math.floor(Math.random() * explanations.length)];
		}

		// Portfolio and investment strategy
		if (/(portfolio|diversify|allocation|strategy|long term|short term|dca|dollar cost average)/.test(t)) {
			const portfolioAdvice = [
				"Diversification is key! 🎯 Don't put all your money in one coin. A good mix might be: 40% BTC, 30% ETH, 20% other large caps, 10% small caps/DeFi. But adjust based on your risk tolerance! 💪",
				"DCA (Dollar Cost Averaging) is a solid strategy! 📈 Invest a fixed amount regularly, regardless of price. This smooths out volatility and removes emotion from investing! 🧠",
				"Portfolio allocation depends on your goals! 🎯 Young and risk-tolerant? More altcoins. Conservative? More BTC/ETH. Retiring soon? Maybe more stablecoins. Know your situation! 👤",
				"Rebalancing is important! ⚖️ When one asset grows too much, sell some and buy others to maintain your target allocation. This forces you to sell high and buy low! 📊"
			];
			return portfolioAdvice[Math.floor(Math.random() * portfolioAdvice.length)];
		}

		return null; // No crypto-related content found
	}

	async function localFallbackReply(userText) {
		const t = normalize(userText);
		
		// Crypto-flavored small talk handler
		const cryptoSmallTalk = [
			// Greetings
			{ pattern: /^(hi|hello|hey|sup|what's up|wassup)\b/, responses: [
				"Yo! Ready to moon or just here to chill? 🚀",
				"Hey there, fellow degen! What's the play?",
				"Sup! Market looking spicy today or what?",
				"Hello! Ready to make some gains or just vibing? 💎"
			]},
			// Thanks
			{ pattern: /(thanks|thank you|ty|thx|appreciate)/, responses: [
				"No prob! That's what we do in this community 💪",
				"You're welcome! Now let's get those gains 📈",
				"Anytime! We're all in this together 🚀",
				"Of course! That's the crypto spirit 🤝"
			]},
			// How are you / status
			{ pattern: /(how are you|how r u|how u doin|how's it going|what's good)/, responses: [
				"Feeling bullish as ever! Market's got me pumped 🔥",
				"Living the crypto life! Ready to HODL or trade?",
				"All good! Just watching charts and waiting for the next pump 📊",
				"Stacking sats and staying green! How about you? 💚"
			]},
			// Compliments
			{ pattern: /(good job|nice|awesome|cool|sick|fire)/, responses: [
				"Thanks! That's the energy we need in this space 🔥",
				"Appreciate it! Let's keep this momentum going 📈",
				"Right back at you! This community is solid 💪",
				"Much love! We're all building something great here 🚀"
			]},
			// Excitement
			{ pattern: /(woah|wow|omg|holy|damn|crazy)/, responses: [
				"I know right?! This space never stops surprising us 🤯",
				"Right?! That's crypto for you - always keeping us on our toes!",
				"Absolutely wild! That's why we love this game 🎯",
				"Insane! Just another day in the crypto world 🌪️"
			]},
			// Farewells
			{ pattern: /(bye|see ya|later|peace|catch you|gotta go)/, responses: [
				"Later! May your portfolio stay green! 💚",
				"Peace out! Don't forget to HODL strong! 💎",
				"See ya! Keep stacking those gains! 📈",
				"Take care! Stay safe out there in these markets! 🛡️"
			]},
			// General positive vibes
			{ pattern: /(nice|sweet|dope|amazing|incredible|fantastic)/, responses: [
				"That's the spirit! Positive vibes only in this space! ✨",
				"Love the energy! That's what makes this community great! 💫",
				"Absolutely! We're all about that good energy here! 🌟",
				"Right on! Keep that positive mindset! 🎯"
			]}
		];

		// Check for small talk patterns
		for (const { pattern, responses } of cryptoSmallTalk) {
			if (pattern.test(t)) {
				return responses[Math.floor(Math.random() * responses.length)];
			}
		}

		// Identity questions
		if (/(your name|who are you|what are you)/.test(t)) return "I'm your crypto-savvy agent! Ready to help with trading, analysis, or just chat about the market. What's the move?";
		if (/(help|what can you do)/.test(t)) return "I can chat about crypto, fetch live prices, analyze trends, and keep track of our conversations. What do you need? 🚀";

		// Crypto knowledge and analysis handler
		const cryptoHandler = await handleCryptoQuestions(t, userText);
		if (cryptoHandler) return cryptoHandler;

		// Safe default fallback without offensive language
		return `I couldn't confidently answer that. You said: "${userText}"`;
	}

	async function handleSend(text) {
		if (!text.trim()) return;
		
		// Create new conversation if none exists
		if (!currentConversationId) {
			const conversation = createConversation();
			currentConversationId = conversation.id;
			renderConversationList();
		}
		
		const userEl = createMessageElement('user', text.trim());
		messages.appendChild(userEl);
		addMessageToConversation(currentConversationId, 'user', text.trim());
		scrollToBottom();

		input.value = '';
		autoGrow(input);

		// Update conversation title if it's the first user message
		if (conversations[currentConversationId].messages.filter(m => m.role === 'user').length === 1) {
			const title = text.trim().length > 30 ? text.trim().substring(0, 30) + '...' : text.trim();
			updateConversationTitle(currentConversationId, title);
		}

		try {
			// If user asks for signal, call /signal
			const t = text.trim().toLowerCase();
			const wantsSignal = /(signal|should i (buy|sell)|buy\??|sell\??|trend detection|trend)/.test(t);
			const wantsBacktest = /(backtest|historical performance|simulate)/.test(t);
			const reply = wantsBacktest ? await callBacktest(text.trim()) : (wantsSignal ? await callSignal(text.trim()) : await callBackend(text.trim()));
			const asstEl = createMessageElement('assistant', reply);
			messages.appendChild(asstEl);
			addMessageToConversation(currentConversationId, 'assistant', reply);
		} catch (error) {
			// Try local fallback before surfacing the error
			try {
				const fallback = await localFallbackReply(text.trim());
				const asstEl = createMessageElement('assistant', fallback);
				messages.appendChild(asstEl);
				addMessageToConversation(currentConversationId, 'assistant', fallback);
			} catch (fallbackError) {
				const errMsg = (error && error.message) ? error.message : 'Unknown error contacting backend';
				const asstEl = createMessageElement('assistant', `⚠️ ${errMsg}`);
				messages.appendChild(asstEl);
				addMessageToConversation(currentConversationId, 'assistant', `⚠️ ${errMsg}`);
				console.error('Chat error:', error, 'Fallback error:', fallbackError);
			}
		} finally {
			typing.classList.add('hidden');
			scrollToBottom();
			renderConversationList();
		}
	}

	form.addEventListener('submit', (e) => {
		e.preventDefault();
		handleSend(input.value);
	});

	input.addEventListener('input', () => autoGrow(input));
	input.addEventListener('keydown', (e) => {
		if (e.key === 'Enter' && !e.shiftKey) {
			e.preventDefault();
			handleSend(input.value);
		}
	});

	newChatBtn?.addEventListener('click', () => {
		startNewConversation();
	});

	// Start alerts helper
	async function startAlerts() {
		try {
			await fetch('http://127.0.0.1:5050/alerts/start', {
				method: 'POST', headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ symbols: ['BTC', 'ETH', 'SOL'], interval_seconds: 60 })
			});
			const asstEl = createMessageElement('assistant', 'Live alerts started for BTC, ETH, SOL (1m checks on 1h trend).');
			messages.appendChild(asstEl); scrollToBottom();
		} catch (_) {}
	}

	exportBtn?.addEventListener('click', () => {
		const transcript = [...messages.querySelectorAll('.msg')].map((li) => {
			const role = li.classList.contains('msg-user') ? 'user' : 'assistant';
			const who = role === 'user' ? 'You' : 'Agent';
			const text = li.querySelector('.content')?.textContent || '';
			return `${who}: ${text}`;
		}).join('\n\n');
		const blob = new Blob([transcript], { type: 'text/plain;charset=utf-8' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url; a.download = `chat-${Date.now()}.txt`;
		document.body.appendChild(a); a.click(); a.remove();
		URL.revokeObjectURL(url);
	});

	clearConvosBtn?.addEventListener('click', () => {
		conversations = {};
		currentConversationId = null;
		saveConversations();
		renderConversationList();
		messages.innerHTML = '';
		const hello = createMessageElement('assistant', 'All conversations cleared. Start a new chat!');
		messages.appendChild(hello);
		scrollToBottom();
	});

	// Add event delegation for conversation switching
	convoList?.addEventListener('click', (e) => {
		const convoBtn = e.target.closest('.convo-btn');
		if (convoBtn) {
			const convId = convoBtn.dataset.convId;
			loadConversation(convId);
		}
	});

	// Initialize
	window.addEventListener('load', () => {
		autoGrow(input);
		renderConversationList();
		
		// If no conversations exist, start a new one
		if (Object.keys(conversations).length === 0) {
			startNewConversation();
		} else {
			// Load the most recent conversation
			const sortedConvs = Object.values(conversations).sort((a, b) => 
				new Date(b.updatedAt) - new Date(a.updatedAt)
			);
			if (sortedConvs.length > 0) {
				loadConversation(sortedConvs[0].id);
			}
		}
		
		scrollToBottom();
		// Optionally auto-start alerts after first load
		startAlerts();
	});
})();

