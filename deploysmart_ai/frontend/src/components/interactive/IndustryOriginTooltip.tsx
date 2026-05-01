import { Tooltip, Box, Text, VStack, Icon, Link, Portal } from '@chakra-ui/react';
import { FaInfoCircle, FaGithub } from 'react-icons/fa';
import { useTranslation } from 'next-i18next';

export const IndustryOriginTooltip = ({ children }: { children: React.ReactNode }) => {
  const { t } = useTranslation('common');
  const calmBlue = "#00F0FF";

  return (
    <Tooltip
      hasArrow
      placement="right"
      bg="#050a14"
      color="white"
      border="1px solid"
      borderColor="brand.neonPink"
      p={5}
      borderRadius="xl"
      // CRITICAL FIX: Use Portal so the tooltip is not clipped by the glass panel
      portalProps={{ appendToParentPortal: true }} 
      label={
        <VStack align="start" spacing={3} maxW="300px">
          <Text fontSize="9px" color="brand.neonPink" fontWeight="bold" letterSpacing="widest">
            {t('industry_origin.obermeyer_label')}
          </Text>
          <Text fontSize="md" fontWeight="bold" color="white">
            {t('industry_origin.obermeyer_title')}
          </Text>
          <Text fontSize="xs" color="gray.400" lineHeight="tall">
            {t('industry_origin.obermeyer_desc')}
          </Text>
          <Box w="full" h="1px" bg="whiteAlpha.200" my={2} />
          <Text fontSize="xs" color={calmBlue} fontStyle="italic">
            {t('industry_origin.obermeyer_aha')}
          </Text>
          <Link 
            href="https://github.com/SmartTasksOrg/deploysmart_ai" 
            isExternal 
            fontSize="10px" 
            color="brand.neonPink"
            display="flex"
            alignItems="center"
          >
            <Icon as={FaGithub} mr={1} /> STAR TO FIX THE TRAP
          </Link>
        </VStack>
      }
    >
      <Box cursor="help" position="relative" display="inline-block" w="full">
        {children}
        <Icon 
          as={FaInfoCircle} 
          position="absolute" 
          top="2" 
          right="2" 
          zIndex={10}
          boxSize={4} 
          color="brand.neonPink" 
        />
      </Box>
    </Tooltip>
  );
};