import { jsx as _jsx } from "react/jsx-runtime";
import { useCallback, useMemo, useSyncExternalStore } from 'react';
import { useChartReference } from './chart-session-resolver';
import { ClassicChartTab } from './ClassicChartTab';
import { KlineTabContent } from './BetterSidebarTab';
import { klineTabTitle, KLINE_TAB_TITLE_ZH } from './sidebar-integration';
import { currentConversationId } from './conversation';
import { InterfaceContext, readAutoOpen, readDisplayMode, resolveDisplayMode } from './mode-preferences';
import { readHostOptions, subscribeHostOptions } from "./host-options.js";
import { registerNativeTab } from './native-sidebar-register';
import { requestSymbolNavigation } from './symbol-navigation';
/**
 * The chart as a tab of the host's own right column.
 *
 * The registration policy lives in `native-sidebar-register.ts`; this module
 * owns the two things that need React or the client context: the tab body and
 * the auto-open trigger. The body is the same chart the Better Sidebar tab
 * draws, mounted against the tab's own conversation.
 */
/**
 * One tab body: the chart of the tab's session.
 *
 * A registered tab can still be opened while the user chose Classic mode, or
 * remain mounted while the host changes Sessions. Only the active conversation
 * can host its chart. Classic mode lends its mounted chart to the visible tab.
 * When that conversation owns the tab, visibility is passed through so a
 * collapsed column does not discard the chart's viewport.
 */
export function NativeKlineTabBody({ sessionId, sessions, useTabInfo }) {
    const visible = useTabInfo().tab.visible;
    const preference = useMemo(readDisplayMode, []);
    const host = useSyncExternalStore(subscribeHostOptions, readHostOptions);
    const mode = resolveDisplayMode(preference, true, host);
    const subscribe = useCallback((listener) => sessions.list.subscribe(listener), [sessions]);
    const activeConversation = useSyncExternalStore(subscribe, () => currentConversationId(sessions.list.getSnapshot()));
    return (_jsx(InterfaceContext.Provider, { value: { preference, mode, available: true }, children: _jsx("div", { "data-dsh-kline-tab": "", style: { width: '100%', height: '100%', minHeight: 0, overflow: 'hidden' }, children: activeConversation !== sessionId
                ? _jsx("div", { role: "status", style: { padding: 16 }, children: klineTabTitle() === KLINE_TAB_TITLE_ZH ? '请先打开此标签所属的对话。' : 'Open the conversation that owns this tab.' })
                : mode === 'classic'
                    ? _jsx(ClassicChartTab, { sessions: sessions, conversationId: sessionId, visible: visible })
                    : _jsx(KlineTabContent, { sessions: sessions, conversationId: sessionId, visible: visible }, sessionId) }) }));
}
/** Reveal the chart tab when an analysis result lands in the conversation on screen. */
function NativeAutoOpen({ sessions, conversationId, bridge }) {
    const onNewChart = useCallback(() => {
        if (readAutoOpen())
            bridge.open();
    }, [bridge]);
    useChartReference(sessions, conversationId, onNewChart);
    return null;
}
/**
 * Auto-open lives in the tab's own session, exactly like the Better Sidebar
 * path; the router decides whether this path is the active interface.
 */
export function NativeSidebarBridgeView({ bridge, sessions }) {
    const subscribe = useCallback((listener) => sessions.list.subscribe(listener), [sessions]);
    const list = useSyncExternalStore(subscribe, () => sessions.list.getSnapshot());
    const activeConversation = currentConversationId(list);
    return activeConversation
        ? _jsx(NativeAutoOpen, { bridge: bridge, sessions: sessions, conversationId: activeConversation }, activeConversation)
        : null;
}
/**
 * Register the chart tab into the host's native right Sidebar.
 *
 * Every host service is optional: a host without `sidebarRightTabs`,
 * `sidebarRight` or `slots` keeps `available() === false` and the plugin's
 * existing interfaces untouched.
 * @param ctx - the client context to register on.
 * @param onChange - called whenever availability changes, so the router repaints.
 * @returns the handle the router and the auto-open path share.
 */
export function registerNativeSidebar(ctx, onChange) {
    let registration;
    const bridge = {
        available: () => registration?.available() ?? false,
        open: () => registration?.open() ?? false,
        openSymbol: (symbol, name) => {
            const sessionId = currentConversationId(ctx.sessions.list.getSnapshot());
            if (sessionId === undefined || registration === undefined || !registration.available())
                return false;
            if (resolveDisplayMode(readDisplayMode(), true, readHostOptions()) === 'classic')
                return false;
            if (typeof symbol !== 'string' || symbol.trim() === '')
                return false;
            if (!registration.open())
                return false;
            return requestSymbolNavigation(sessionId, symbol, name);
        },
    };
    ctx.inject(['sidebarRightTabs', 'sidebarRight', 'slots'], scope => {
        scope.effect(() => {
            const tabs = scope.get('sidebarRightTabs');
            const navigation = scope.get('sidebarRight');
            const slots = scope.get('slots');
            if (tabs === undefined || navigation === undefined || slots === undefined)
                return () => { };
            const next = registerNativeTab({ tabs, navigation, slots }, {
                body: NativeKlineTabBody,
                bodyProps: (sessionId) => ({ sessions: ctx.sessions, sessionId }),
                onChange,
            });
            registration = next;
            onChange();
            return () => {
                registration = undefined;
                next.dispose();
                onChange();
            };
        }, 'dsh-kline: native right sidebar tab');
    });
    return bridge;
}
