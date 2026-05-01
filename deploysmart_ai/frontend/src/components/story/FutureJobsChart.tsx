import React from 'react';
import { Box, Heading, Text, VStack } from '@chakra-ui/react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';
import { useTranslation } from 'next-i18next';

const DATA = [
  { year: '2024', human: 100, ai: 5 },
  { year: '2025', human: 90, ai: 25 },
  { year: '2026', human: 60, ai: 65 },
  { year: '2027', human: 30, ai: 95 },
  { year: '2028', human: 10, ai: 150 },
];

export const FutureJobsChart = () => {
  const { t } = useTranslation('home');

  return (
    // [FIX] Removed hardcoded height 'h=400px'. Now fills parent container properly.
    <Box className="vos-glass" p={4} borderRadius="xl" border="1px solid" borderColor="brand.electricBlue" w="full" h="full">
        <VStack align="start" mb={2} spacing={0}>
            <Heading size="sm" color="brand.electricBlue">{t('future_jobs.title')}</Heading>
            <Text fontSize="xs" color="gray.400">{t('future_jobs.subtitle')}</Text>
        </VStack>
        
        {/* Chart Container - strictly bounded */}
        <Box w="full" h="calc(100% - 40px)" minH="200px">
            <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={DATA} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <defs>
                        <linearGradient id="colorHuman" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#FF5A5F" stopOpacity={0.8}/>
                            <stop offset="95%" stopColor="#FF5A5F" stopOpacity={0}/>
                        </linearGradient>
                        <linearGradient id="colorAi" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#4A90E2" stopOpacity={0.8}/>
                            <stop offset="95%" stopColor="#4A90E2" stopOpacity={0}/>
                        </linearGradient>
                    </defs>
                    <XAxis dataKey="year" stroke="#718096" tick={{fontSize: 10}} />
                    <YAxis stroke="#718096" tick={{fontSize: 10}} />
                    <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" vertical={false} />
                    <Tooltip 
                        contentStyle={{ backgroundColor: '#050a14', border: '1px solid #4A90E2', borderRadius: '8px' }} 
                        itemStyle={{ fontSize: '12px' }}
                    />
                    <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }}/>
                    <Area 
                        type="monotone" 
                        dataKey="human" 
                        stroke="#FF5A5F" 
                        fillOpacity={1} 
                        fill="url(#colorHuman)" 
                        name={t('future_jobs.legend_human')} 
                    />
                    <Area 
                        type="monotone" 
                        dataKey="ai" 
                        stroke="#4A90E2" 
                        fillOpacity={1} 
                        fill="url(#colorAi)" 
                        name={t('future_jobs.legend_ai')} 
                    />
                </AreaChart>
            </ResponsiveContainer>
        </Box>
    </Box>
  );
};