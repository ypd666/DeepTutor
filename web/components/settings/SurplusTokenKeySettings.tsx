"use client";

import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  Trash2,
} from "lucide-react";
import { useTranslation } from "react-i18next";

import { apiFetch, apiUrl } from "@/lib/api";
import { inputClass } from "./shared";

type CredentialStatus = {
  configured: boolean;
  base_url: string;
  key_hint: string;
  validated_at: string;
  model_count?: number;
};

const EMPTY_STATUS: CredentialStatus = {
  configured: false,
  base_url: "",
  key_hint: "",
  validated_at: "",
};

async function responseMessage(response: Response): Promise<string> {
  const payload = await response.json().catch(() => ({}));
  return typeof payload.detail === "string"
    ? payload.detail
    : `HTTP ${response.status}`;
}

export function SurplusTokenKeySettings() {
  const { t } = useTranslation();
  const [status, setStatus] = useState<CredentialStatus>(EMPTY_STATUS);
  const [apiKey, setApiKey] = useState("");
  const [showKey, setShowKey] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [removing, setRemoving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    let active = true;
    apiFetch(apiUrl("/api/v1/settings/surplus-token"))
      .then(async (response) => {
        if (!response.ok) throw new Error(await responseMessage(response));
        const payload = (await response.json()) as CredentialStatus;
        if (active) setStatus(payload);
      })
      .catch((reason: unknown) => {
        if (active)
          setError(reason instanceof Error ? reason.message : String(reason));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const connect = async () => {
    const key = apiKey.trim();
    if (!key) return;
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      const response = await apiFetch(
        apiUrl("/api/v1/settings/surplus-token"),
        {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ api_key: key }),
        },
      );
      if (!response.ok) throw new Error(await responseMessage(response));
      const payload = (await response.json()) as CredentialStatus;
      setStatus(payload);
      setApiKey("");
      setShowKey(false);
      setSuccess(
        payload.model_count
          ? t("Connected. {{count}} models available.", {
              count: payload.model_count,
            })
          : t("SurplusToken API key connected."),
      );
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setSaving(false);
    }
  };

  const disconnect = async () => {
    setRemoving(true);
    setError("");
    setSuccess("");
    try {
      const response = await apiFetch(
        apiUrl("/api/v1/settings/surplus-token"),
        { method: "DELETE" },
      );
      if (!response.ok) throw new Error(await responseMessage(response));
      setStatus((await response.json()) as CredentialStatus);
      setSuccess(t("SurplusToken API key disconnected."));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setRemoving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-32 items-center justify-center text-[var(--muted-foreground)]">
        <Loader2 className="h-5 w-5 animate-spin" aria-label={t("Loading")} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section className="border-t border-[var(--border)]/60 pt-5">
        <div className="flex items-start gap-3">
          <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-emerald-500/10 text-emerald-600 dark:text-emerald-400">
            {status.configured ? (
              <CheckCircle2 className="h-4 w-4" />
            ) : (
              <KeyRound className="h-4 w-4" />
            )}
          </div>
          <div className="min-w-0 flex-1">
            <div className="text-[13.5px] font-medium text-[var(--foreground)]">
              {status.configured
                ? t("SurplusToken connected")
                : t("Connect SurplusToken")}
            </div>
            <div className="mt-1 text-[12px] text-[var(--muted-foreground)]">
              {status.configured
                ? t("API key {{hint}}", { hint: status.key_hint })
                : t("A SurplusToken API key is required for model requests.")}
            </div>
          </div>
        </div>
      </section>

      <section className="space-y-4 border-t border-[var(--border)]/60 pt-5">
        <label className="block">
          <span className="mb-1.5 block text-[12px] font-medium text-[var(--foreground)]">
            {t("Base URL")}
          </span>
          <input
            className={`${inputClass} cursor-not-allowed opacity-70`}
            value={status.base_url}
            readOnly
          />
        </label>

        <label className="block">
          <span className="mb-1.5 block text-[12px] font-medium text-[var(--foreground)]">
            {status.configured ? t("Replace API Key") : t("API Key")}
          </span>
          <div className="relative">
            <input
              className={`${inputClass} pr-10`}
              type={showKey ? "text" : "password"}
              value={apiKey}
              autoComplete="off"
              placeholder={t("API Key")}
              onChange={(event) => setApiKey(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") void connect();
              }}
            />
            <button
              type="button"
              className="absolute right-1 top-1 flex h-8 w-8 items-center justify-center rounded-md text-[var(--muted-foreground)] hover:bg-[var(--muted)] hover:text-[var(--foreground)]"
              onClick={() => setShowKey((value) => !value)}
              title={showKey ? t("Hide API Key") : t("Show API Key")}
            >
              {showKey ? (
                <EyeOff className="h-4 w-4" />
              ) : (
                <Eye className="h-4 w-4" />
              )}
            </button>
          </div>
        </label>

        <div className="flex items-center justify-between gap-4">
          <div className="min-h-5 text-[12px]">
            {error && <span className="text-red-500">{error}</span>}
            {!error && success && (
              <span className="text-emerald-600 dark:text-emerald-400">
                {success}
              </span>
            )}
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {status.configured && (
              <button
                type="button"
                className="inline-flex h-9 items-center gap-2 rounded-md border border-[var(--border)] px-3 text-[12px] font-medium text-red-600 hover:bg-red-500/5 disabled:opacity-50"
                disabled={removing || saving}
                onClick={() => void disconnect()}
              >
                {removing ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Trash2 className="h-3.5 w-3.5" />
                )}
                {t("Disconnect")}
              </button>
            )}
            <button
              type="button"
              className="inline-flex h-9 items-center gap-2 rounded-md bg-[var(--foreground)] px-3 text-[12px] font-medium text-[var(--background)] disabled:cursor-not-allowed disabled:opacity-50"
              disabled={!apiKey.trim() || saving || removing}
              onClick={() => void connect()}
            >
              {saving && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              {status.configured ? t("Replace Key") : t("Connect")}
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}
