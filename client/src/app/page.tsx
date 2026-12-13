"use client";

import React, { useEffect, useState } from "react";
import {
  fetchStats,
  fetchNews,
  fetchOpportunities,
  fetchProfile,
  fetchSources,
  fetchSavedItems,
  fetchApplications,
  fetchNotifications,
  syncNewsFeeds,
  fetchCurrentUser,
  fetchChanceOptimizer,
  DashboardStats,
  Article,
  Opportunity,
  UserProfile,
  Source,
  SavedItem,
  ApplicationItem,
  NotificationListResponse,
  AuthUser,
  AuthResponse,
  ChanceOptimizerResponse,
} from "@/services/api";
import { Sidebar, NavTab } from "@/components/Sidebar";
import { Header } from "@/components/Header";
import { OverviewView } from "@/components/OverviewView";
import { NewsView } from "@/components/NewsView";
import { OpportunitiesView } from "@/components/OpportunitiesView";
import { DeadlinesView } from "@/components/DeadlinesView";
import { ProfileView } from "@/components/ProfileView";
import { SourcesView } from "@/components/SourcesView";
import { SavedAndApplicationsView } from "@/components/SavedAndApplicationsView";
import { NotificationsDrawer } from "@/components/NotificationsDrawer";
import { TechBlogsAndTasksView } from "@/components/TechBlogsAndTasksView";
import { SecurityAdvisoriesView } from "@/components/SecurityAdvisoriesView";
import { AuthModal } from "@/components/AuthModal";
import { AccountDetailsModal } from "@/components/AccountDetailsModal";
import { MobileBottomNav } from "@/components/MobileBottomNav";
import { Loader2 } from "lucide-react";

export default function Home() {
  const [currentTab, setCurrentTab] = useState<NavTab>("overview");
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [news, setNews] = useState<Article[]>([]);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [chanceData, setChanceData] = useState<ChanceOptimizerResponse | null>(null);
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [sources, setSources] = useState<Source[]>([]);
  const [savedItems, setSavedItems] = useState<SavedItem[]>([]);
  const [applications, setApplications] = useState<ApplicationItem[]>([]);
  const [notifications, setNotifications] = useState<NotificationListResponse>({
    unread_count: 0,
    items: [],
  });
  const [notificationsOpen, setNotificationsOpen] = useState<boolean>(false);
  const [authModalOpen, setAuthModalOpen] = useState<boolean>(false);
  const [authModalTab, setAuthModalTab] = useState<"signin" | "register">("signin");
  const [accountModalOpen, setAccountModalOpen] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);

  const loadData = async () => {
    try {
      const [
        statsData,
        newsData,
        oppsData,
        optimizerData,
        profileData,
        sourcesData,
        savedData,
        appsData,
        notifsData,
        sessionData,
      ] = await Promise.all([
        fetchStats().catch(() => null),
        fetchNews("All", 25, undefined, 2).catch(() => []),
        fetchOpportunities().catch(() => []),
        fetchChanceOptimizer().catch(() => null),
        fetchProfile().catch(() => null),
        fetchSources().catch(() => []),
        fetchSavedItems().catch(() => []),
        fetchApplications().catch(() => []),
        fetchNotifications().catch(() => ({ unread_count: 0, items: [] })),
        fetchCurrentUser().catch(() => null),
      ]);

      setStats(statsData);
      setNews(newsData);
      setOpportunities(oppsData);
      setChanceData(optimizerData);
      setProfile(profileData);
      setSources(sourcesData);
      setSavedItems(savedData);
      setApplications(appsData);
      setNotifications(notifsData);
      if (sessionData && sessionData.user) {
        setAuthUser(sessionData.user);
      }
    } catch (err) {
      console.error("Error loading intelligence data", err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      await syncNewsFeeds();
    } catch (err) {
      console.warn("Live feed sync failed, falling back to cached records", err);
    }
    await loadData();
    setRefreshing(false);
  };

  const handleProfileUpdated = (updated: UserProfile) => {
    setProfile(updated);
    // Reload opportunities & stats with recalculated matches
    loadData();
  };

  const handleAuthSuccess = (res: AuthResponse) => {
    setAuthUser(res.user);
    if (res.profile) {
      setProfile((prev) => (prev ? { ...prev, ...res.profile } : (res.profile as any)));
    }
    loadData();
  };

  const handleSignOut = () => {
    setAuthUser(null);
    loadData();
  };

  return (
    <div className="flex min-h-screen bg-[#F7F8FC] bg-tech-grid text-slate-900 font-sans antialiased">
      {/* Navigation Sidebar */}
      <Sidebar
        currentTab={currentTab}
        onTabChange={setCurrentTab}
        matchedCount={stats?.matched_opportunities}
        deadlinesCount={stats?.upcoming_deadlines_count}
        savedCount={applications.length}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <Header
          profile={profile}
          authUser={authUser}
          onRefresh={handleRefresh}
          isRefreshing={refreshing}
          unreadNotificationsCount={notifications.unread_count}
          onToggleNotifications={() => setNotificationsOpen(true)}
          onOpenAuthModal={(tab) => {
            setAuthModalTab(tab || "signin");
            setAuthModalOpen(true);
          }}
          onOpenAccountModal={() => setAccountModalOpen(true)}
          news={news}
          opportunities={opportunities}
          sources={sources}
          onNavigate={setCurrentTab}
        />

        <main className="flex-1 p-4 sm:p-6 md:p-8 overflow-y-auto pb-24 md:pb-8">
          {loading ? (
            <div className="h-96 flex flex-col items-center justify-center gap-3 text-slate-500">
              <Loader2 className="w-8 h-8 animate-spin text-[#635BDB]" />
              <div className="flex items-center gap-2 font-mono text-xs text-slate-600 bg-white px-3 py-1.5 rounded-full border border-slate-200 shadow-sm">
                <span className="w-2 h-2 rounded-full bg-[#8BDCC0] animate-pulse"></span>
                <span>[SYS::CONNECTING_INTELLIGENCE_ENGINE]</span>
              </div>
            </div>
          ) : (
            <>
              {currentTab === "overview" && (
                <OverviewView
                  stats={stats}
                  news={news}
                  opportunities={opportunities}
                  profile={profile}
                  authUser={authUser}
                  chanceData={chanceData}
                  onNavigate={setCurrentTab}
                />
              )}

              {currentTab === "news" && <NewsView news={news} onRefresh={loadData} />}

              {currentTab === "opportunities" && (
                <OpportunitiesView
                  opportunities={opportunities}
                  applications={applications}
                  chanceData={chanceData}
                  onRefresh={loadData}
                  onNavigate={setCurrentTab}
                />
              )}

              {currentTab === "deadlines" && (
                <DeadlinesView opportunities={opportunities} />
              )}

              {currentTab === "saved" && (
                <SavedAndApplicationsView
                  savedItems={savedItems}
                  applications={applications}
                  onRefresh={loadData}
                />
              )}

              {currentTab === "tasks" && <TechBlogsAndTasksView />}

              {currentTab === "security" && <SecurityAdvisoriesView />}

              {currentTab === "profile" && profile && (
                <ProfileView
                  profile={profile}
                  onProfileUpdated={handleProfileUpdated}
                />
              )}

              {currentTab === "sources" && <SourcesView sources={sources} />}
            </>
          )}
        </main>
      </div>

      {/* Notifications Drawer */}
      <NotificationsDrawer
        isOpen={notificationsOpen}
        onClose={() => setNotificationsOpen(false)}
        notifications={notifications.items}
        unreadCount={notifications.unread_count}
        onRefresh={loadData}
      />

      {/* Auth Modal (Sign In / Register / Quick Demo Logins) */}
      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onSuccess={handleAuthSuccess}
        initialTab={authModalTab}
      />

      {/* Account Details & Session Modal */}
      <AccountDetailsModal
        isOpen={accountModalOpen}
        onClose={() => setAccountModalOpen(false)}
        profile={profile}
        authUser={authUser}
        onNavigateToProfile={() => setCurrentTab("profile")}
        onOpenSwitchAccount={() => {
          setAuthModalTab("signin");
          setAuthModalOpen(true);
        }}
        onSignOut={handleSignOut}
      />

      {/* Mobile Native Bottom Navigation (iOS & Android) */}
      <MobileBottomNav
        activeTab={currentTab}
        onTabChange={setCurrentTab}
        newsCount={news.length}
        matchesCount={stats?.matched_opportunities}
        deadlinesCount={stats?.upcoming_deadlines_count}
        savedCount={applications.length + savedItems.length}
      />
    </div>
  );
}
