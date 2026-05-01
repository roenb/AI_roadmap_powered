import React, { useEffect } from 'react';
import { useToast, Button } from '@chakra-ui/react';
import { FaLightbulb } from 'react-icons/fa';

export const NotificationStrategist = () => {
  const toast = useToast();

  const triggerFounderAlert = async () => {
    if (!("Notification" in window)) return;

    const permission = await Notification.requestPermission();
    if (permission === "granted") {
      new Notification("A Note from the Founder", {
        body: "Did you know I patented this alert mechanism in 2004? (US Patent 7,XXX,XXX). I abandoned billions to build *this* system for you. Use your brain or lose it.",
        icon: "/favicon.ico",
        tag: "founder_secret"
      });
    }
  };

  useEffect(() => {
    const hasSeen = localStorage.getItem('iaiso_founder_alert');
    if (!hasSeen) {
        const timer = setTimeout(() => {
            toast({
                position: 'top-right',
                duration: 10000,
                render: () => (
                    <Button 
                        onClick={() => { triggerFounderAlert(); localStorage.setItem('iaiso_founder_alert', 'true'); }}
                        colorScheme="purple" 
                        variant="solid"
                        leftIcon={<FaLightbulb />}
                        size="sm"
                        boxShadow="0 0 20px purple"
                    >
                        Incoming Signal: Founder's Message
                    </Button>
                )
            });
        }, 5000);
        return () => clearTimeout(timer);
    }
  }, []);

  return null;
};