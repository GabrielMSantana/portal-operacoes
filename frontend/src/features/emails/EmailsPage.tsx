import AnalyticsPanel from "@/components/charts/AnalyticsPanel";
import ChartCard from "@/components/charts/ChartCard";
import { BarChart, LineChart } from "@/components/charts/SimpleCharts";
import FeedbackToastBridge from "@/components/ui/FeedbackToastBridge";
import KpiCard from "@/components/ui/KpiCard";
import PageHeader from "@/components/ui/PageHeader";
import { formatNumber, formatPercent } from "@/lib/format";
import type { EmailDashboard } from "@/services/emailsApi";

import EmailExportacao from "./EmailExportacao";
import EmailFiltrosForm from "./EmailFiltrosForm";
import { useEmailDashboard } from "./useEmailDashboard";

/** "2026-05-09" vira "09/05" no eixo do gráfico. */
const formatarDiaMes = (label: string) => label.slice(5).split("-").reverse().join("/");

function Indicadores({ resumo }: { resumo: EmailDashboard["resumo"] }) {
  return (
    <section className="kpi-grid" aria-label="Indicadores do período">
      <KpiCard label="Total de envios" value={formatNumber(resumo.total_envios)} />
      <KpiCard label="Tempo médio até o envio" value={`${formatNumber(resumo.tempo_medio_envio / 60, 1)} min`} />
      <KpiCard label="Taxa de sucesso" value={formatPercent(resumo.taxa_sucesso_pct)} tone="success" />
      <KpiCard label="Taxa de erro" value={formatPercent(resumo.taxa_erro_pct)} tone="warning" />
    </section>
  );
}

function Graficos({ dashboard }: { dashboard: EmailDashboard }) {
  const linhas = [
    { title: "Envios da semana", dados: dashboard.envios_por_semana, maxAxisLabels: 7 },
    { title: "Envios do mês", dados: dashboard.envios_por_mes, maxAxisLabels: 8 },
  ];
  const barras = [
    { title: "Envios por carteira", dados: dashboard.envios_por_carteira.map((item) => [item.carteira, item.total_envios] as const) },
    { title: "Envios por grupo", dados: dashboard.envios_por_grupo.map((item) => [item.grupo, item.total_envios] as const) },
    { title: "Envios por canal", dados: dashboard.envios_por_canal.map((item) => [item.canal, item.total_envios] as const) },
    { title: "Templates mais usados", dados: dashboard.templates.map((item) => [item.id_template, item.total_envios] as const) },
  ];

  return (
    <div className="analytics-grid analytics-grid--three">
      {linhas.map(({ title, dados, maxAxisLabels }) => (
        <ChartCard key={title} title={title}>
          <LineChart
            label={title}
            data={dados.map((item) => ({ label: item.periodo, value: item.total_envios }))}
            axisLabelFormatter={formatarDiaMes}
            maxAxisLabels={maxAxisLabels}
          />
        </ChartCard>
      ))}
      {barras.map(({ title, dados }) => (
        <ChartCard key={title} title={title}>
          <BarChart data={dados.map(([label, value]) => ({ label, value }))} />
        </ChartCard>
      ))}
    </div>
  );
}

export default function EmailsPage() {
  const { filtros, dashboard, params, loading, error, feedback, setFeedback, load } = useEmailDashboard();

  return (
    <div className="stack-lg">
      <FeedbackToastBridge feedback={feedback} successTitle="Consulta concluída" errorTitle="Falha no painel de e-mails" />
      <PageHeader
        eyebrow="Analytics / E-mail"
        title="Painel de e-mails"
        description="Monitore envios e identifique volume, distribuição e desvios operacionais."
      />

      <EmailFiltrosForm
        filtros={filtros}
        params={params}
        loading={loading}
        onSubmit={(nextParams) => void load(nextParams, true)}
      />

      {loading && !dashboard ? (
        <div className="page-loader" role="status">
          Carregando indicadores...
        </div>
      ) : null}
      {error && !dashboard ? <div className="alert alert--danger">{error}</div> : null}

      {dashboard ? (
        <div className={`stack-lg${loading ? " dashboard-refreshing" : ""}`} aria-busy={loading}>
          <Indicadores resumo={dashboard.resumo} />
          <AnalyticsPanel
            eyebrow="Volume"
            title="Monitore tendência e distribuição"
            description="Acompanhe a variação no tempo e a distribuição por carteira, grupo e canal."
          >
            <Graficos dashboard={dashboard} />
          </AnalyticsPanel>
          <AnalyticsPanel
            eyebrow="Investigação"
            title="Exporte dados operacionais"
            description="Selecione o recorte desejado e gere o CSV conforme o período aplicado."
          >
            <EmailExportacao
              dashboard={dashboard}
              params={params}
              onError={(message) => setFeedback({ type: "danger", message })}
            />
          </AnalyticsPanel>
        </div>
      ) : null}
    </div>
  );
}
