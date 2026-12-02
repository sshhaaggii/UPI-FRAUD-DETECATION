import React from 'react';
import { api } from '../services/api';
import { ManualScoringForm } from '../components/simulator/ManualScoringForm';
import { SimulationResult } from '../components/simulator/SimulationResult';
import { ErrorAlert } from '../components/common/ErrorAlert';

interface SimulatorPageProps {
  onInspectDetail: (id: string) => void;
}

export const SimulatorPage: React.FC<SimulatorPageProps> = ({ onInspectDetail }) => {
  const [simulationResult, setSimulationResult] = React.useState<any | null>(null);
  const [isLoading, setIsLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const handleSimulate = async (payload: any) => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await api.scoreTransaction(payload);
      setSimulationResult(res);
    } catch (err: any) {
      setError(err.message || 'Scoring engine evaluation failed.');
      throw err; // let ManualScoringForm display inline validation
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div>
      {error && (
        <ErrorAlert message={error} onRetry={() => setError(null)} />
      )}
      <ManualScoringForm onSimulate={handleSimulate} isLoading={isLoading} />
      <SimulationResult result={simulationResult} onInspectDetail={onInspectDetail} />
    </div>
  );
};
