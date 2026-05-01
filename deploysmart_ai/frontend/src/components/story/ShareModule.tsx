import React, { useState } from 'react';
import { 
  HStack, Button, Text, useToast, Icon, Tooltip, VStack, SimpleGrid, Box, useClipboard 
} from '@chakra-ui/react';
import { 
  FaTwitter, FaLinkedin, FaReddit, FaFacebook, FaLink, FaArrowDown, 
  FaDiscord, FaSlack, FaWhatsapp, FaEnvelope 
} from 'react-icons/fa';
import { useTranslation } from 'next-i18next';

type ShareModuleProps = {
  challenge: string;
  hashtags?: string[];
  nudge: string;
  onNext?: () => void;
  compact?: boolean;
};

export const ShareModule = ({ 
  challenge, 
  hashtags = [], 
  nudge, 
  onNext, 
  compact = false 
}: ShareModuleProps) => {
  
  const { t } = useTranslation('common');
  const toast = useToast();
  const [lastAction, setLastAction] = useState<string | null>(null);

  const SHARE_URL = "https://deploysmart_ai.org/forecast"; 
  const tags = hashtags.join(' ');
  const fullText = `${challenge} ${tags}`;
  
  const { onCopy } = useClipboard(`${fullText} ${SHARE_URL}`);

  const handleAction = async (platform: string) => {
    setLastAction(platform);
    onCopy();

    let url = '';
    let successMsg = t('share.status.link_opened');
    
    switch (platform) {
      case 'twitter':
        url = `https://twitter.com/intent/tweet?text=${encodeURIComponent(challenge)}&url=${SHARE_URL}&hashtags=${hashtags.map(h=>h.replace('#','')).join(',')}`;
        successMsg = t('share.status.opening', { platform: 'Twitter' });
        break;
      
      case 'reddit':
        url = `https://www.reddit.com/submit?url=${SHARE_URL}&title=${encodeURIComponent(challenge)}`;
        successMsg = t('share.status.opening', { platform: 'Reddit' });
        break;

      case 'linkedin':
        url = `https://www.linkedin.com/sharing/share-offsite/?url=${SHARE_URL}`; 
        successMsg = t('share.status.clipboard_hint');
        break;

      case 'facebook':
        url = `https://www.facebook.com/sharer/sharer.php?u=${SHARE_URL}`;
        successMsg = t('share.status.clipboard_hint');
        break;
        
      case 'whatsapp':
        url = `https://wa.me/?text=${encodeURIComponent(fullText + " " + SHARE_URL)}`;
        successMsg = t('share.status.opening', { platform: 'WhatsApp' });
        break;

      case 'email':
        url = `mailto:?subject=${encodeURIComponent(t('share.email_subject'))}&body=${encodeURIComponent(fullText + "\n\n" + SHARE_URL)}`;
        successMsg = t('share.status.opening', { platform: 'Mail' });
        break;

      case 'discord':
      case 'slack':
        successMsg = t('share.status.chat_hint');
        break;

      case 'copy':
        successMsg = t('share.status.manual_hint');
        break;

      default:
        break;
    }

    if (url) window.open(url, '_blank');

    toast({
      title: platform === 'copy' ? t('share.status.copied') : t('share.status.ready'),
      description: successMsg,
      status: "success",
      duration: 3000,
      position: "top",
      isClosable: true,
      variant: "solid"
    });

    if (onNext) {
      setTimeout(() => {
        onNext();
        setLastAction(null); 
      }, 2500);
    }
  };

  return (
    <VStack 
      spacing={compact ? 3 : 6} 
      mt={compact ? 0 : 8} 
      pt={compact ? 0 : 6} 
      width="full" 
      borderTop={compact ? "none" : "1px solid"} 
      borderColor="whiteAlpha.100"
    >
      {!compact && (
        <>
          <Text fontSize="sm" color="gray.500" fontStyle="italic" textAlign="center">
            {nudge}
          </Text>

          <Box bg="whiteAlpha.50" p={4} borderRadius="md" borderLeft="4px solid" borderColor="brand.neonPink" w="full">
            <Text fontSize="md" color="white" fontWeight="bold" fontFamily="heading" mb={2}>
              "{challenge}"
            </Text>
            <Text fontSize="xs" color="brand.electricBlue">
              {tags} • {SHARE_URL}
            </Text>
          </Box>
        </>
      )}

      <VStack spacing={1} w="full">
        <Text fontSize="10px" color="gray.500" textTransform="uppercase" letterSpacing="widest">
          {t('share.deploy_label')}
        </Text>
        
        <SimpleGrid columns={{ base: 4, md: 8 }} spacing={3} pt={2} w="full" justifyItems="center">
          <Tooltip label={t('share.platforms.twitter')} bg="gray.800">
            <Button size="sm" colorScheme="twitter" variant="ghost" onClick={() => handleAction('twitter')}><Icon as={FaTwitter} boxSize={5} /></Button>
          </Tooltip>
          
          <Tooltip label={t('share.platforms.linkedin')} bg="gray.800">
            <Button size="sm" colorScheme="linkedin" variant="ghost" onClick={() => handleAction('linkedin')}><Icon as={FaLinkedin} boxSize={5} /></Button>
          </Tooltip>

          <Tooltip label={t('share.platforms.reddit')} bg="gray.800">
            <Button size="sm" colorScheme="orange" variant="ghost" onClick={() => handleAction('reddit')}><Icon as={FaReddit} boxSize={5} /></Button>
          </Tooltip>

          <Tooltip label={t('share.platforms.discord')} bg="gray.800">
            <Button size="sm" color="purple.400" variant="ghost" onClick={() => handleAction('discord')}><Icon as={FaDiscord} boxSize={5} /></Button>
          </Tooltip>

          <Tooltip label={t('share.platforms.slack')} bg="gray.800">
            <Button size="sm" color="green.400" variant="ghost" onClick={() => handleAction('slack')}><Icon as={FaSlack} boxSize={5} /></Button>
          </Tooltip>
          
          <Tooltip label={t('share.platforms.whatsapp')} bg="gray.800">
            <Button size="sm" colorScheme="whatsapp" variant="ghost" onClick={() => handleAction('whatsapp')}><Icon as={FaWhatsapp} boxSize={5} /></Button>
          </Tooltip>

          <Tooltip label={t('share.platforms.email')} bg="gray.800">
            <Button size="sm" color="gray.400" variant="ghost" onClick={() => handleAction('email')}><Icon as={FaEnvelope} boxSize={5} /></Button>
          </Tooltip>

          <Tooltip label={t('share.platforms.facebook')} bg="gray.800">
            <Button size="sm" colorScheme="facebook" variant="ghost" onClick={() => handleAction('facebook')}><Icon as={FaFacebook} boxSize={5} /></Button>
          </Tooltip>
        </SimpleGrid>
      </VStack>

      <HStack>
        <Tooltip label={t('share.status.manual_hint')} bg="gray.800">
          <Button size="xs" variant="outline" color="gray.500" leftIcon={<FaLink />} onClick={() => handleAction('copy')}>
             {t('share.copy_link')}
          </Button>
        </Tooltip>

        {!lastAction && onNext && (
          <Button variant="link" size="xs" color="gray.600" rightIcon={<FaArrowDown />} onClick={onNext} _hover={{ color: 'white' }}>
            {t('share.skip')}
          </Button>
        )}
      </HStack>
    </VStack>
  );
};