import React, { createContext, useState, useEffect, useContext } from "react";
import { useTranslation } from "next-i18next";

export const LangContext = createContext({
  lang: "en",
  changeLang: () => {},
});

export const LangProvider = ({ children }) => {
  const { i18n } = useTranslation();
  const [lang, setLang] = useState("en");

  useEffect(() => {
    if (i18n && i18n.language) {
      setLang(i18n.language);
    }
  }, [i18n]);

  const changeLang = (newLang) => {
    if (i18n) {
      i18n.changeLanguage(newLang);
      setLang(newLang);
    }
  };

  return (
    <LangContext.Provider value={{ lang, changeLang }}>
      {children}
    </LangContext.Provider>
  );
};

export const useLang = () => useContext(LangContext);