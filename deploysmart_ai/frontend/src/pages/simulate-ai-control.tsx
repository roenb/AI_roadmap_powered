import React from 'react';
import Head from 'next/head';
import { Box } from '@chakra-ui/react';
import { serverSideTranslations } from 'next-i18next/serverSideTranslations';
import { useTranslation } from 'next-i18next';
import MainLayout from '../components/Layout/MainLayout';
import { ControlSimulator } from '../components/simulator/ControlSimulator'; 

/**
 * PAGE: Simulate AI Control
 * * Logic Delegation:
 * - This page handles Browser Meta and high-level Layout.
 * - The mechanical HUD (Stability, Reset, GitHub Star) is now self-contained 
 * within the <ControlSimulator /> component to ensure physical sync 
 * with the engine and correct Z-Index stacking.
 */
export default function SimulateControlPage() {
  const { t } = useTranslation('simulator'); 

  return (
    <MainLayout>
      <Head>
        <title>{`> ${t('header.title')} [BETA]`}</title>
        <meta name="description" content={t('header.subtitle')} />
      </Head>

      {/* The full mechanical HUD is now inside <ControlSimulator /> 
         positioned absolute to this relative container. 
      */}
      <Box position="relative" h="calc(100vh - 100px)" w="full" overflow="hidden">
        <ControlSimulator />
      </Box>
    </MainLayout>
  );
}

export async function getStaticProps({ locale }: any) {
  return {
    props: {
      ...(await serverSideTranslations(locale ?? 'en', ['common', 'simulator', 'framework'])),
    },
  };
}