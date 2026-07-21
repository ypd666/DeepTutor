"use client";

import { Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";

import { ServiceConfigEditor } from "@/components/settings/ServiceConfigEditor";
import { SurplusTokenKeySettings } from "@/components/settings/SurplusTokenKeySettings";
import { SettingsPageHeader } from "@/components/settings/shared";
import { useAuthStatus } from "@/hooks/useAuthStatus";

export default function LlmSettingsPage() {
  const { t } = useTranslation();
  const auth = useAuthStatus();
  const managedUser = auth.enabled && auth.authenticated && !auth.isAdmin;
  return (
    <div>
      <SettingsPageHeader
        title={t("LLM")}
        description={t(
          managedUser
            ? "Connect your SurplusToken API key for model requests."
            : "Configure language model profiles. The active model is used for chat and most agent reasoning.",
        )}
      />
      {auth.loading ? (
        <div className="flex h-32 items-center justify-center text-[var(--muted-foreground)]">
          <Loader2 className="h-5 w-5 animate-spin" aria-label={t("Loading")} />
        </div>
      ) : managedUser ? (
        <SurplusTokenKeySettings />
      ) : (
        <ServiceConfigEditor service="llm" />
      )}
    </div>
  );
}
