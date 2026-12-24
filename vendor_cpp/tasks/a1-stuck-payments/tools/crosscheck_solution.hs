-- Independent Haskell cross-check of the a1 C++ reference (not a model-facing reference; the task is C++ only).
module Main (main) where

import qualified Data.ByteString.Char8 as B
import Data.Char (isDigit, isUpper)
import Data.List (foldl', sortOn)
import qualified Data.Map.Strict as M
import Data.Time.Calendar (fromGregorian, toModifiedJulianDay)
import Text.Printf (printf)

data Payment = Payment
  { pMerchant :: !B.ByteString
  , pAmount :: !Int
  , pSandbox :: !Bool
  }

data St = St
  { creates :: !(M.Map B.ByteString Payment)
  , sends :: !(M.Map B.ByteString (M.Map Int Int)) -- pay -> try -> local seconds
  , replies :: [(B.ByteString, Int, Int)] -- pay, try, local seconds
  , now :: !(Maybe Int)
  }

offset :: Int
offset = 5 * 3600 -- UTC = local + 5h

-- "YYYY-MM-DD<sep>HH:MM:SS" at the start -> seconds
parseDT :: Char -> B.ByteString -> Maybe Int
parseDT sep s
  | B.length s < 19 = Nothing
  | not ok = Nothing
  | otherwise =
      Just
        ( fromIntegral (toModifiedJulianDay (fromGregorian (fromIntegral (num 0 4)) (num 5 2) (num 8 2))) * 86400
            + num 11 2 * 3600
            + num 14 2 * 60
            + num 17 2
        )
  where
    at = B.index s
    digs i n = all (isDigit . at) [i .. i + n - 1]
    num i n = read (B.unpack (B.take n (B.drop i s))) :: Int
    ok =
      digs 0 4 && at 4 == '-' && digs 5 2 && at 7 == '-' && digs 8 2 && at 10 == sep
        && digs 11 2 && at 13 == ':' && digs 14 2 && at 16 == ':' && digs 17 2

-- key=value with non-empty value
kv :: B.ByteString -> B.ByteString -> Maybe B.ByteString
kv key tok = case B.stripPrefix (key <> B.pack "=") tok of
  Just v | not (B.null v) -> Just v
  _ -> Nothing

digitsOnly :: B.ByteString -> Maybe Int
digitsOnly v
  | not (B.null v) && B.all isDigit v = fmap fst (B.readInt v)
  | otherwise = Nothing

bump :: Int -> St -> St
bump t st = st {now = Just (maybe t (max t) (now st))}

step :: St -> B.ByteString -> St
step st line0
  | B.length line >= 20, Just t <- parseDT 'T' line, B.index line 19 == 'Z' =
      case B.split ' ' (B.drop 20 line) of
        (e : [b, p, tr, r])
          | B.null e
          , b == B.pack "BANK"
          , Just pay <- kv (B.pack "pay") p
          , Just n <- kv (B.pack "try") tr >>= digitsOnly
          , Just _ <- kv (B.pack "result") r ->
              let local = t - offset
               in bump local st {replies = (pay, n, local) : replies st}
        _ -> st
  | Just t <- parseDT ' ' line =
      let rest = B.drop 19 line
       in case B.uncons rest of
            Just (' ', body)
              | let w = B.takeWhile isUpper body
              , not (B.null w)
              , let after = B.drop (B.length w) body
              , B.null after || B.head after == ' ' ->
                  record t (B.split ' ' body) (bump t st)
            _ -> st
  | otherwise = st
  where
    line = if not (B.null line0) && B.last line0 == '\r' then B.init line0 else line0
    record t toks s = case toks of
      (c : p : m : a : env)
        | c == B.pack "CREATE"
        , env == [] || env == [B.pack "env=sandbox"]
        , Just pay <- kv (B.pack "pay") p
        , Just merch <- kv (B.pack "merchant") m
        , Just amt <- kv (B.pack "amount") a >>= digitsOnly ->
            s {creates = M.insert pay (Payment merch amt (not (null env))) (creates s)}
      [c, p, tr]
        | c == B.pack "SEND"
        , Just pay <- kv (B.pack "pay") p
        , Just n <- kv (B.pack "try") tr >>= digitsOnly ->
            s {sends = M.insertWith M.union pay (M.singleton n t) (sends s)}
      _ -> s

main :: IO ()
main = do
  input <- B.getContents
  let st = foldl' step (St M.empty M.empty [] Nothing) (B.lines input)
      heard =
        M.fromList
          [ (pay, ())
          | (pay, n, t) <- replies st
          , Just tries <- [M.lookup pay (sends st)]
          , Just s <- [M.lookup n tries]
          , t - s >= 0
          , t - s <= 15 * 60
          ]
      nowT = maybe 0 id (now st)
      rows =
        [ ((first, pay), line)
        | (pay, tries) <- M.toList (sends st)
        , Just p <- [M.lookup pay (creates st)]
        , not (pSandbox p)
        , not (M.member pay heard)
        , let ts = M.elems tries
              first = minimum ts
              latest = maximum ts
        , nowT - latest >= 15 * 60
        , let line =
                B.unpack pay ++ " " ++ B.unpack (pMerchant p) ++ " "
                  ++ printf "%d.%02d" (pAmount p `div` 100) (pAmount p `mod` 100)
                  ++ " " ++ show (M.size tries)
        ]
  mapM_ (putStrLn . snd) (sortOn fst rows)
