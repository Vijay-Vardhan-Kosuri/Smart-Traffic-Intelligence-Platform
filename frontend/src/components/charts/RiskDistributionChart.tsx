import React from 'react';
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from 'recharts';
import { getRiskHex } from '../../utils/riskStyles';

export const RiskDistributionChart: React.FC<{
  data: { category: string; count: number }[];
}> = ({ data }) => (
  <div className="h-52">
    <ResponsiveContainer width="100%" height="100%">
      <PieChart>
        <Pie data={data} dataKey="count" nameKey="category" innerRadius={45} outerRadius={75} paddingAngle={3}>
          {data.map((entry) => (
            <Cell key={entry.category} fill={getRiskHex(entry.category)} />
          ))}
        </Pie>
        <Tooltip />
      </PieChart>
    </ResponsiveContainer>
  </div>
);
