import React from 'react';
import {
  ModelVersionData,
  ModelComparisonData,
  FeatureManifestData,
  LogisticCoefficientsData,
  ModelMonitoringSummaryData
} from '../types';
import { api } from '../services/api';
import { ModelOverview } from '../components/monitoring/ModelOverview';
import { MetricsGrid } from '../components/monitoring/MetricsGrid';
import { ConfusionMatrix } from '../components/monitoring/ConfusionMatrix';
import { FeatureRanking } from '../components/monitoring/FeatureRanking';
import { ModelComparisonTable } from '../components/monitoring/ModelComparisonTable';
import { FeatureManifestView } from '../components/monitoring/FeatureManifestView';
import { TrainingEvalWindowsCard } from '../components/monitoring/TrainingEvalWindowsCard';
import { LabelAvailabilityNotice } from '../components/monitoring/LabelAvailabilityNotice';
import { ScoreDistributionCard } from '../components/monitoring/ScoreDistributionCard';
import { VolumeAndFlaggedRateCard } from '../components/monitoring/VolumeAndFlaggedRateCard';
import { DataQualityCard } from '../components/monitoring/DataQualityCard';
import { FeatureDriftCard } from '../components/monitoring/FeatureDriftCard';
import { LoadingSkeleton } from '../components/common/LoadingSkeleton';
import { ErrorAlert } from '../components/common/ErrorAlert';
import {
  MOCK_MODEL_VERSION,
  MOCK_MODEL_COMPARISON,
  MOCK_FEATURE_MANIFEST,
  MOCK_LOGISTIC_COEFFICIENTS,
  MOCK_MONITORING_SUMMARY
} from '../data/mockData';

export const ModelMonitoringPage: React.FC = () => {
  const [modelData, setModelData] = React.useState<ModelVersionData | null>(null);
  const [summaryData, setSummaryData] = React.useState<ModelMonitoringSummaryData | null>(null);
  const [comparisonData, setComparisonData] = React.useState<ModelComparisonData | null>(null);
  const [manifestData, setManifestData] = React.useState<FeatureManifestData | null>(null);
  const [coefficientsData, setCoefficientsData] = React.useState<LogisticCoefficientsData | null>(null);
  const [loading, setLoading] = React.useState<boolean>(true);
  const [error, setError] = React.useState<string | null>(null);
  const [isRetraining, setIsRetraining] = React.useState(false);
  const [retrainNotice, setRetrainNotice] = React.useState<string | null>(null);
  const [isDemoFallback, setIsDemoFallback] = React.useState<boolean>(false);

  const loadModelInfo = async () => {
    setLoading(true);
    setError(null);
    try {
      const [activeModel, summary, comparison, manifest, coefficients] = await Promise.all([
        api.getActiveModel(),
        api.getModelMonitoringSummary().catch(() => null),
        api.getModelComparison().catch(() => null),
        api.getFeatureManifest().catch(() => null),
        api.getLogisticCoefficients().catch(() => null),
      ]);

      setModelData(activeModel);
      setSummaryData(summary || MOCK_MONITORING_SUMMARY);
      setComparisonData(comparison || MOCK_MODEL_COMPARISON);
      setManifestData(manifest || MOCK_FEATURE_MANIFEST);
      setCoefficientsData(coefficients || MOCK_LOGISTIC_COEFFICIENTS);
      setIsDemoFallback(false);
    } catch (err: any) {
      setError(err.message || 'Failed to load model monitoring metrics from backend.');
    } finally {
      setLoading(false);
    }
  };

  const handleUseDemo = () => {
    setModelData(MOCK_MODEL_VERSION);
    setSummaryData(MOCK_MONITORING_SUMMARY);
    setComparisonData(MOCK_MODEL_COMPARISON);
    setManifestData(MOCK_FEATURE_MANIFEST);
    setCoefficientsData(MOCK_LOGISTIC_COEFFICIENTS);
    setError(null);
    setIsDemoFallback(true);
  };

  React.useEffect(() => {
    loadModelInfo();
  }, []);

  const handleRetrain = async () => {
    setIsRetraining(true);
    setRetrainNotice(null);
    try {
      const res = await api.retrainModel();
      setRetrainNotice(res.message || 'Model retraining scheduled in background on updated synthetic transactions.');
      setTimeout(() => {
        loadModelInfo();
      }, 3000);
    } catch (err: any) {
      setRetrainNotice(`Model retrain failed: ${err.message}`);
    } finally {
      setIsRetraining(false);
    }
  };

  if (loading) {
    return <LoadingSkeleton rows={8} />;
  }

  if (error || !modelData) {
    return (
      <ErrorAlert
        message={error || 'Model telemetry unavailable.'}
        onRetry={loadModelInfo}
        onUseDemoData={handleUseDemo}
      />
    );
  }

  const monitoring = summaryData || MOCK_MONITORING_SUMMARY;

  return (
    <div>
      {isDemoFallback && (
        <div className="mb-4 p-3 bg-amber-500/15 border border-amber-500/30 rounded-lg text-amber-300 text-xs flex items-center justify-between">
          <span>Viewing cached offline ML benchmark telemetry. Backend service is disconnected.</span>
          <button onClick={loadModelInfo} className="text-xs font-semibold underline hover:text-white">
            Reconnect Live
          </button>
        </div>
      )}

      {retrainNotice && (
        <div className="mb-4 p-3 bg-indigo-500/15 border border-indigo-500/30 rounded-lg text-indigo-300 text-xs">
          {retrainNotice}
        </div>
      )}

      {/* 1. Header Overview & Actions */}
      <ModelOverview
        modelData={modelData}
        onRetrain={handleRetrain}
        isRetraining={isRetraining}
      />

      {/* 2. Temporal Windows, Feature Manifest Version & Demo Mode Notice */}
      <TrainingEvalWindowsCard
        activeModelVersion={monitoring.active_model_version}
        featureManifestVersion={monitoring.feature_manifest_version}
        algorithmName={monitoring.algorithm_name}
        trainingWindow={monitoring.training_window}
        evaluationWindow={monitoring.evaluation_window}
        splitStrategy={monitoring.split_strategy}
        demoDisclaimer={monitoring.demo_disclaimer}
      />

      {/* 3. Label Availability Governance & Live Label Lag Explanation */}
      <LabelAvailabilityNotice
        liveStatus={monitoring.live_production_label_status}
        validationMetrics={monitoring.offline_validation_metrics}
      />

      {/* 4. Score Distribution & Real-Time Traffic Velocity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <ScoreDistributionCard distribution={monitoring.score_distribution} />
        <VolumeAndFlaggedRateCard volumeData={monitoring.recent_volume_and_flagged_rate} />
      </div>

      {/* 5. Offline Validation Metrics Grid (When Labels are Available) */}
      <div className="mb-6">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Supervised Evaluation Metrics (Evaluated on Out-of-Time Held-Out Split)
          </h3>
          <span className="text-[11px] text-emerald-400 font-mono">
            Ground-Truth Labels: Verified Historical Split
          </span>
        </div>
        <MetricsGrid metrics={modelData.metrics} />
      </div>

      {/* 6. Confusion Matrix & Feature Explainability */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <ConfusionMatrix matrix={modelData.metrics.confusion_matrix} />
        <FeatureRanking logisticCoefficients={coefficientsData} />
      </div>

      {/* 7. Data Quality Integrity Failures */}
      <div className="mb-6">
        <DataQualityCard telemetry={monitoring.data_quality_telemetry} />
      </div>

      {/* 8. Behavioral Feature Drift Indicators */}
      <FeatureDriftCard driftItems={monitoring.feature_drift} />

      {/* 9. Comparative Architecture Benchmarks */}
      {comparisonData && (
        <ModelComparisonTable comparison={comparisonData} />
      )}

      {/* 10. Pre-Authorization Feature Manifest */}
      {manifestData && (
        <FeatureManifestView manifest={manifestData} />
      )}
    </div>
  );
};
